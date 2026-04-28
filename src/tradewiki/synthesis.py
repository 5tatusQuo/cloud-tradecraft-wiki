from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable

from tradewiki.evidence import EvidenceCard
from tradewiki.llm import DryRunProvider, LLMProvider

PAGE_SECTIONS = ("summary", "tradecraft", "detection", "response", "tools")
SECTION_TITLES = {
    "summary": "Executive Summary",
    "tradecraft": "Tradecraft",
    "detection": "Detection Opportunities",
    "response": "Response Checklist",
    "tools": "Tooling And Commands",
}


@dataclass(frozen=True)
class PageContext:
    title: str
    slug: str
    topics: list[str]


def normalize_claim(text: str) -> str:
    text = " ".join(text.split()).strip()
    replacements = {
        "This article, and its accompanying decision tree , provide guidance for": "Guidance covers",
        "This article explains": "Guidance covers",
        "Do you suspect that you're experiencing problems with": "Investigate",
        "The simplest way to verify": "Verify",
        "Microsoft Defender Experts uncovered": "Microsoft reported",
        "Microsoft Defender Researchers uncovered": "Microsoft reported",
        "In my opinion ": "",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text


def compact_claim(text: str, *, max_length: int = 240) -> str:
    claim = normalize_claim(text)
    if len(claim) <= max_length:
        return claim
    for separator in (". ", "; ", ", "):
        boundary = claim.rfind(separator, 0, max_length)
        if boundary > 80:
            return claim[: boundary + 1].rstrip(",;:") + "."
    return claim[: max_length - 1].rsplit(" ", 1)[0].rstrip(",;:") + "."


def unique_cards(cards: Iterable[EvidenceCard]) -> list[EvidenceCard]:
    seen: set[str] = set()
    unique: list[EvidenceCard] = []
    for card in cards:
        key = compact_claim(card.claim, max_length=120).lower()
        if key in seen:
            continue
        seen.add(key)
        unique.append(card)
    return unique


def group_cards(cards: list[EvidenceCard]) -> dict[str, list[EvidenceCard]]:
    grouped: dict[str, list[EvidenceCard]] = defaultdict(list)
    for card in unique_cards(cards):
        grouped[card.section_hint if card.section_hint in PAGE_SECTIONS else "summary"].append(card)
    return grouped


def render_bullets(cards: list[EvidenceCard], *, limit: int, fallback: str) -> list[str]:
    rendered: list[str] = []
    for card in cards[:limit]:
        rendered.append(f"- {compact_claim(card.claim)} {card.citation()}")
    return rendered or [fallback]


def render_kql(cards: list[EvidenceCard], *, limit: int = 3) -> list[str]:
    rendered: list[str] = []
    for card in [card for card in cards if card.kql][:limit]:
        rendered.extend(["```kql", card.kql or "", "```", f"Source: {card.citation()}", ""])
    return rendered


def render_source_notes(cards: list[EvidenceCard]) -> list[str]:
    by_revision: dict[str, EvidenceCard] = {}
    for card in cards:
        by_revision.setdefault(card.source_revision, card)
    return [
        f"- `{revision}`: {card.source_title or 'Untitled source'} {card.citation()}"
        for revision, card in sorted(by_revision.items())
    ]


def deterministic_page(context: PageContext, cards: list[EvidenceCard]) -> str:
    grouped = group_cards(cards)
    lines = [f"# {context.title}", ""]

    lines.extend(["## Executive Summary", ""])
    lines.extend(
        render_bullets(
            grouped["summary"],
            limit=5,
            fallback="No source-backed summary evidence is available yet",
        )
    )

    lines.extend(["", "## Tradecraft", ""])
    lines.extend(
        render_bullets(
            grouped["tradecraft"],
            limit=7,
            fallback="No source-backed tradecraft evidence is available yet",
        )
    )

    lines.extend(["", "## Detection Opportunities", ""])
    lines.extend(
        render_bullets(
            grouped["detection"],
            limit=5,
            fallback="No source-backed detection evidence is available yet",
        )
    )
    kql = render_kql(grouped["detection"])
    if kql:
        lines.extend(["", "### KQL", ""])
        lines.extend(kql)

    lines.extend(["## Response Checklist", ""])
    lines.extend(
        render_bullets(
            grouped["response"],
            limit=6,
            fallback="No source-backed response evidence is available yet",
        )
    )

    lines.extend(["", "## Tooling And Commands", ""])
    lines.extend(
        render_bullets(
            grouped["tools"],
            limit=5,
            fallback="No source-backed tool or command evidence is available yet",
        )
    )

    lines.extend(["", "## Source Notes", ""])
    lines.extend(render_source_notes(cards) or ["No approved source revisions are attached"])
    return "\n".join(lines).strip() + "\n"


def render_synthesis_prompt(context: PageContext, cards: list[EvidenceCard], template: str) -> str:
    card_lines = [
        (
            f"- section={card.section_hint}; source={card.source_revision}; "
            f"claim={card.claim}; quote={card.quote}"
        )
        for card in cards
    ]
    return (
        f"{template.strip()}\n\n"
        f"Page title: {context.title}\n"
        f"Slug: {context.slug}\n"
        f"Topics: {', '.join(context.topics)}\n\n"
        "Evidence cards:\n"
        + "\n".join(card_lines)
    )


def synthesize_page(
    *,
    context: PageContext,
    cards: list[EvidenceCard],
    provider: LLMProvider,
    prompt_template: str,
) -> str:
    if isinstance(provider, DryRunProvider):
        return deterministic_page(context, cards)
    return provider.complete(render_synthesis_prompt(context, cards, prompt_template))
