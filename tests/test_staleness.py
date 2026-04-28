from pathlib import Path

from tradewiki.io import write_yaml
from tradewiki.staleness import stale_pages


def test_candidates_mark_matching_pages_possibly_stale(tmp_path: Path) -> None:
    registry = tmp_path / "sources" / "registry.yaml"
    candidates = tmp_path / "sources" / "candidates.yaml"
    wiki_dir = tmp_path / "wiki"
    page = wiki_dir / "topics" / "aitm.md"

    write_yaml(
        registry,
        {
            "sources": [
                {
                    "id": "src1",
                    "title": "Source",
                    "url": "https://example.test",
                    "tags": ["aitm"],
                    "status": "approved",
                    "revisions": [],
                }
            ]
        },
    )
    write_yaml(
        candidates,
        {
            "candidates": [
                {
                    "id": "cand1",
                    "title": "Candidate",
                    "url": "https://example.test/new",
                    "tags": ["aitm"],
                }
            ]
        },
    )
    page.parent.mkdir(parents=True)
    page.write_text(
        """---
title: AiTM
slug: aitm
topics: [aitm]
source_revisions: []
last_compiled: null
staleness_inputs: []
---

# AiTM
""",
        encoding="utf-8",
    )

    report = stale_pages(registry_path=registry, wiki_dir=wiki_dir, candidates_path=candidates)

    assert "aitm" in report["possibly_stale"]
    assert "matching-candidate:cand1" in report["possibly_stale"]["aitm"]["reasons"]
