from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx

from tradewiki.io import read_text, read_yaml, write_text, write_yaml
from tradewiki.models import SourceRevision, utc_now_iso
from tradewiki.normalize import normalized_markdown
from tradewiki.revisions import content_hash, revision_id


class IngestError(RuntimeError):
    """Raised when an approved source cannot be ingested."""


def load_registry(path: Path) -> list[dict[str, Any]]:
    return list(read_yaml(path).get("sources") or [])


def approved_sources(path: Path) -> list[dict[str, Any]]:
    return [source for source in load_registry(path) if source.get("status", "approved") == "approved"]


def fetch_source_content(source: dict[str, Any]) -> str:
    if source.get("local_path"):
        return read_text(Path(source["local_path"]))

    url = source.get("url")
    if not url:
        raise IngestError(f"Source {source.get('id')} has no URL or local_path")

    response = httpx.get(url, follow_redirects=True, timeout=30.0)
    response.raise_for_status()
    return response.text


def normalize_source(source: dict[str, Any], raw_content: str) -> SourceRevision:
    normalized = normalized_markdown(
        title=str(source.get("title") or source.get("id") or "Untitled Source"),
        url=str(source.get("url") or ""),
        content=raw_content,
    )
    rev_id = revision_id(str(source["id"]), normalized)
    return SourceRevision(
        source_id=str(source["id"]),
        revision_id=rev_id,
        url=str(source.get("url") or ""),
        title=str(source.get("title") or source["id"]),
        content_hash=content_hash(normalized),
        retrieved_at=utc_now_iso(),
        tags=list(source.get("tags") or []),
        path=f"data/normalized/{source['id']}/{rev_id}.md",
    )


def write_normalized_revision(
    source: dict[str, Any],
    revision: SourceRevision,
    raw_content: str,
    *,
    output_root: Path,
) -> Path:
    normalized = normalized_markdown(revision.title, revision.url, raw_content)
    artifact_path = output_root / source["id"] / f"{revision.revision_id}.md"
    metadata = {
        "source_id": revision.source_id,
        "revision_id": revision.revision_id,
        "url": revision.url,
        "title": revision.title,
        "content_hash": revision.content_hash,
        "retrieved_at": revision.retrieved_at,
        "tags": revision.tags,
    }
    content = "---\n" + "\n".join(f"{key}: {value}" for key, value in metadata.items()) + "\n---\n\n"
    write_text(artifact_path, content + normalized)
    return artifact_path


def ingest_registry(*, registry_path: Path, output_root: Path) -> list[SourceRevision]:
    registry_doc = read_yaml(registry_path)
    sources = list(registry_doc.get("sources") or [])
    revisions: list[SourceRevision] = []

    for source in sources:
        if source.get("status", "approved") != "approved":
            continue
        raw_content = fetch_source_content(source)
        revision = normalize_source(source, raw_content)
        artifact_path = write_normalized_revision(
            source,
            revision,
            raw_content,
            output_root=output_root,
        )
        revision_dict = revision.as_dict() | {"path": str(artifact_path.as_posix())}
        existing = list(source.get("revisions") or [])
        if not any(item.get("revision_id") == revision.revision_id for item in existing):
            existing.append(revision_dict)
        source["revisions"] = existing
        revisions.append(revision)

    registry_doc["sources"] = sources
    write_yaml(registry_path, registry_doc)
    return revisions
