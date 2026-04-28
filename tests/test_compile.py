from pathlib import Path

from tradewiki.compile import compile_page, compile_pages
from tradewiki.io import write_text, write_yaml


def test_compile_page_generates_content_from_source_revision(tmp_path: Path) -> None:
    registry = tmp_path / "sources" / "registry.yaml"
    source_path = tmp_path / "data" / "normalized" / "src1" / "src1-rev.md"
    page = tmp_path / "wiki" / "topics" / "aitm.md"
    prompt = tmp_path / "prompts" / "compile_page.md"

    write_yaml(
        registry,
        {
            "sources": [
                {
                    "id": "src1",
                    "title": "AiTM Source",
                    "url": "https://example.test",
                    "tags": ["aitm", "phishing"],
                    "status": "approved",
                    "revisions": [
                        {
                            "revision_id": "src1-rev",
                            "path": "data/normalized/src1/src1-rev.md",
                        }
                    ],
                }
            ]
        },
    )
    write_text(
        source_path,
        """---
revision_id: src1-rev
title: AiTM Source
---

Attackers used adversary-in-the-middle phishing to capture a session token.
Defenders should detect anomalous sign-in activity and revoke session cookies.
SigninLogs
| where IPAddress == "x"
""",
    )
    write_text(
        page,
        """---
title: AiTM
slug: aitm
topics: [aitm, phishing]
source_revisions: [src1-rev]
last_compiled: null
staleness_inputs: []
---

# AiTM
""",
    )
    write_text(prompt, "Compile the page.")

    rendered = compile_page(page_path=page, registry_path=registry, prompt_path=prompt)

    assert "Attackers used adversary-in-the-middle phishing" in rendered
    assert "[src:src1-rev]" in rendered
    assert "SigninLogs" in rendered


def test_compile_pages_skips_pages_without_source_revisions(tmp_path: Path) -> None:
    registry = tmp_path / "sources" / "registry.yaml"
    page = tmp_path / "wiki" / "topics" / "empty.md"
    prompt = tmp_path / "prompts" / "compile_page.md"

    write_yaml(registry, {"sources": []})
    write_text(
        page,
        """---
title: Empty
slug: empty
topics: []
source_revisions: []
last_compiled: null
staleness_inputs: []
---

# Empty
""",
    )
    write_text(prompt, "Compile the page.")

    assert compile_pages(wiki_dir=tmp_path / "wiki", registry_path=registry, prompt_path=prompt) == []
