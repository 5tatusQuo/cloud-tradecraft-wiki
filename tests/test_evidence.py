from pathlib import Path

from tradewiki.evidence import extract_evidence_cards
from tradewiki.io import write_text, write_yaml


def test_extract_evidence_cards_removes_boilerplate_and_finds_query(tmp_path: Path) -> None:
    registry = tmp_path / "sources" / "registry.yaml"
    source = tmp_path / "data" / "normalized" / "src1" / "src1-rev.md"

    write_yaml(
        registry,
        {
            "sources": [
                {
                    "id": "src1",
                    "title": "Source",
                    "url": "https://example.test",
                    "tags": ["aitm", "phishing"],
                    "revisions": [{"revision_id": "src1-rev", "path": "data/normalized/src1/src1-rev.md"}],
                }
            ]
        },
    )
    write_text(
        source,
        """---
title: Source
---

Skip to main content
The attacker used adversary-in-the-middle phishing to capture a session token.
SigninLogs
| where IPAddress == "x"
""",
    )

    cards = extract_evidence_cards(
        registry_path=registry,
        revision_ids=["src1-rev"],
        page_topics=["aitm", "phishing"],
    )

    assert any("session token" in card.claim for card in cards)
    assert any(card.kql and "SigninLogs" in card.kql for card in cards)
    assert all("Skip to" not in card.claim for card in cards)
