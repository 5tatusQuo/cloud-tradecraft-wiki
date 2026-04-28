from pathlib import Path

from tradewiki.io import write_yaml
from tradewiki.validate import validate_wiki


def test_validate_accepts_known_citation(tmp_path: Path) -> None:
    registry = tmp_path / "sources" / "registry.yaml"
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
                    "revisions": [{"revision_id": "src1-abc", "path": "data/normalized/src1/src1-abc.md"}],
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
source_revisions: [src1-abc]
last_compiled: "2026-04-28T00:00:00Z"
staleness_inputs: []
---

# AiTM

Claim with citation. [src:src1-abc]
""",
        encoding="utf-8",
    )

    result = validate_wiki(wiki_dir=wiki_dir, registry_path=registry)

    assert result.ok


def test_validate_rejects_unknown_citation(tmp_path: Path) -> None:
    registry = tmp_path / "sources" / "registry.yaml"
    wiki_dir = tmp_path / "wiki"
    page = wiki_dir / "topics" / "aitm.md"

    write_yaml(registry, {"sources": []})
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

Claim with citation. [src:missing]
""",
        encoding="utf-8",
    )

    result = validate_wiki(wiki_dir=wiki_dir, registry_path=registry)

    assert not result.ok
    assert any("unknown source citations" in error for error in result.errors)


def test_strict_validate_rejects_fluff_and_uncited_claim(tmp_path: Path) -> None:
    registry = tmp_path / "sources" / "registry.yaml"
    wiki_dir = tmp_path / "wiki"
    page = wiki_dir / "topics" / "consent.md"

    write_yaml(registry, {"sources": []})
    page.parent.mkdir(parents=True)
    page.write_text(
        """---
title: Consent
slug: consent
topics: []
source_revisions: []
last_compiled: null
staleness_inputs: []
---

# Consent

- Do you suspect that you're experiencing problems with illicit consent grants right now?
""",
        encoding="utf-8",
    )

    result = validate_wiki(wiki_dir=wiki_dir, registry_path=registry, strict=True)

    assert not result.ok
    assert any("fluff phrase" in error for error in result.errors)
    assert any("uncited generated claim" in error for error in result.errors)
