from __future__ import annotations

from pathlib import Path

from tradewiki.io import read_yaml, write_yaml


def promote_candidate(
    candidate_id: str,
    *,
    candidates_path: Path,
    registry_path: Path,
    trust_tier: str = "secondary",
) -> dict:
    candidates_doc = read_yaml(candidates_path)
    registry_doc = read_yaml(registry_path)

    candidates = list(candidates_doc.get("candidates") or [])
    candidate = next((item for item in candidates if item.get("id") == candidate_id), None)
    if candidate is None:
        raise ValueError(f"Candidate not found: {candidate_id}")

    sources = list(registry_doc.get("sources") or [])
    if any(source.get("url") == candidate.get("url") for source in sources):
        raise ValueError(f"Source already exists for URL: {candidate.get('url')}")

    source = {
        "id": candidate_id.replace("cand-", "src-"),
        "title": candidate["title"],
        "url": candidate["url"],
        "source_type": "web",
        "trust_tier": trust_tier,
        "tags": candidate.get("tags") or [],
        "status": "approved",
        "revisions": [],
    }
    sources.append(source)
    registry_doc["sources"] = sources
    write_yaml(registry_path, registry_doc)

    candidates_doc["candidates"] = [item for item in candidates if item.get("id") != candidate_id]
    write_yaml(candidates_path, candidates_doc)
    return source
