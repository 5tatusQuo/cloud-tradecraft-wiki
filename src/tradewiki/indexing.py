from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any

from tradewiki.markdown import parse_front_matter
from tradewiki.io import read_yaml, write_yaml


def read_markdown_metadata(path: Path) -> tuple[dict[str, Any], str]:
    return parse_front_matter(path.read_text(encoding="utf-8"))


def build_source_index(registry_path: Path) -> dict[str, Any]:
    registry = read_yaml(registry_path)
    revisions: dict[str, Any] = {}
    sources_by_tag: dict[str, list[str]] = defaultdict(list)

    for source in registry.get("sources") or []:
        source_id = source.get("id")
        for tag in source.get("tags") or []:
            sources_by_tag[tag].append(source_id)
        for revision in source.get("revisions") or []:
            revisions[revision["revision_id"]] = {
                "source_id": source_id,
                "title": source.get("title"),
                "url": source.get("url"),
                "tags": source.get("tags") or [],
                "path": revision.get("path"),
            }

    return {
        "revisions": revisions,
        "sources_by_tag": dict(sorted(sources_by_tag.items())),
    }


def build_topic_index(wiki_dir: Path) -> dict[str, Any]:
    pages: dict[str, Any] = {}
    topics: dict[str, list[str]] = defaultdict(list)
    for path in sorted(wiki_dir.rglob("*.md")):
        metadata, _ = read_markdown_metadata(path)
        slug = metadata.get("slug") or path.stem
        rel_path = path.as_posix()
        page_topics = list(metadata.get("topics") or [])
        pages[slug] = {
            "path": rel_path,
            "title": metadata.get("title") or slug,
            "topics": page_topics,
            "source_revisions": list(metadata.get("source_revisions") or []),
        }
        for topic in page_topics:
            topics[topic].append(slug)

    return {"pages": pages, "topics": dict(sorted(topics.items()))}


def write_indexes(*, registry_path: Path, wiki_dir: Path, index_dir: Path) -> dict[str, Any]:
    index_dir.mkdir(parents=True, exist_ok=True)
    source_index = build_source_index(registry_path)
    topic_index = build_topic_index(wiki_dir)
    write_yaml(index_dir / "sources.yaml", source_index)
    write_yaml(index_dir / "topics.yaml", topic_index)
    return {"sources": source_index, "topics": topic_index}
