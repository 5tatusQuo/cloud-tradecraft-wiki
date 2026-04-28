from __future__ import annotations

from typing import Any

import yaml


def parse_front_matter(markdown: str) -> tuple[dict[str, Any], str]:
    if not markdown.startswith("---\n"):
        return {}, markdown
    _, rest = markdown.split("---\n", 1)
    metadata_text, separator, content = rest.partition("\n---\n")
    if not separator:
        return {}, markdown
    metadata = yaml.safe_load(metadata_text) or {}
    return dict(metadata), content.lstrip("\n")


def render_front_matter(metadata: dict[str, Any], content: str) -> str:
    metadata_text = yaml.safe_dump(metadata, sort_keys=False, allow_unicode=False).strip()
    return f"---\n{metadata_text}\n---\n\n{content.strip()}\n"
