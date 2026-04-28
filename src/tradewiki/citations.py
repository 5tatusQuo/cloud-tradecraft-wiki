from __future__ import annotations

import re

CITATION_RE = re.compile(r"\[src:([A-Za-z0-9_.:-]+)\]")


def extract_citations(markdown: str) -> list[str]:
    return CITATION_RE.findall(markdown)


def has_placeholder_citation(markdown: str) -> bool:
    lowered = markdown.lower()
    return "[src:todo]" in lowered or "[src:placeholder]" in lowered or "[citation needed]" in lowered


def cited_claim_lines(markdown: str) -> list[tuple[int, str]]:
    lines: list[tuple[int, str]] = []
    in_fence = False
    for line_number, line in enumerate(markdown.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or not stripped or stripped.startswith("#") or stripped.startswith("---"):
            continue
        if stripped.startswith("-") or stripped.endswith("."):
            lines.append((line_number, line))
    return lines
