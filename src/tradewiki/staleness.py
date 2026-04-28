from __future__ import annotations

from pathlib import Path
from typing import Any

from tradewiki.indexing import build_source_index, build_topic_index
from tradewiki.io import read_yaml, write_yaml


def stale_pages(
    *,
    registry_path: Path,
    wiki_dir: Path,
    candidates_path: Path | None = None,
) -> dict[str, Any]:
    source_index = build_source_index(registry_path)
    topic_index = build_topic_index(wiki_dir)
    known_revisions = set(source_index["revisions"])
    report: dict[str, Any] = {"stale": {}, "possibly_stale": {}}

    for slug, page in topic_index["pages"].items():
        page_revisions = set(page.get("source_revisions") or [])
        missing = sorted(page_revisions - known_revisions)
        if missing:
            report["stale"][slug] = {
                "path": page["path"],
                "reasons": [f"missing-source-revision:{revision}" for revision in missing],
            }

        page_topics = set(page.get("topics") or [])
        newer_matches = []
        for revision_id, revision in source_index["revisions"].items():
            if revision_id in page_revisions:
                continue
            if page_topics.intersection(revision.get("tags") or []):
                newer_matches.append(revision_id)
        if newer_matches:
            report["possibly_stale"].setdefault(slug, {"path": page["path"], "reasons": []})
            report["possibly_stale"][slug]["reasons"].extend(
                f"unreferenced-matching-revision:{revision}" for revision in sorted(newer_matches)
            )

    if candidates_path and candidates_path.exists():
        candidates = read_yaml(candidates_path).get("candidates") or []
        for slug, page in topic_index["pages"].items():
            page_topics = set(page.get("topics") or [])
            matches = [
                candidate["id"]
                for candidate in candidates
                if page_topics.intersection(candidate.get("tags") or [])
            ]
            if matches:
                report["possibly_stale"].setdefault(slug, {"path": page["path"], "reasons": []})
                report["possibly_stale"][slug]["reasons"].extend(
                    f"matching-candidate:{candidate_id}" for candidate_id in sorted(matches)
                )

    return report


def write_staleness_report(
    *,
    registry_path: Path,
    wiki_dir: Path,
    candidates_path: Path,
    output_path: Path,
) -> dict[str, Any]:
    report = stale_pages(
        registry_path=registry_path,
        wiki_dir=wiki_dir,
        candidates_path=candidates_path,
    )
    write_yaml(output_path, report)
    return report
