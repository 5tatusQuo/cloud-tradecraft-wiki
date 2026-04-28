from __future__ import annotations

from pathlib import Path
from typing import Any

from tradewiki.evidence import extract_evidence_cards
from tradewiki.indexing import build_source_index, read_markdown_metadata
from tradewiki.io import read_text, write_text
from tradewiki.llm import LLMProvider, provider_from_name
from tradewiki.markdown import render_front_matter
from tradewiki.models import utc_now_iso
from tradewiki.quality import review_page_quality
from tradewiki.synthesis import PageContext, synthesize_page

BOILERPLATE_PREFIXES = (
    "Skip to ",
    "Microsoft Security",
    "Why Microsoft Security",
    "Pricing",
    "Services",
    "Partners",
    "Contact Sales",
    "Start free trial",
    "Share",
    "Feedback",
    "Was this page helpful",
    "Your Privacy Choices",
    "Theme",
    "Table of contents",
    "In this article",
)

SECTION_TERMS = {
    "summary": [
        "attack",
        "phishing",
        "token",
        "oauth",
        "consent",
        "session",
        "compromise",
        "microsoft",
    ],
    "tradecraft": [
        "attacker",
        "phishing",
        "session",
        "cookie",
        "token",
        "mfa",
        "inbox",
        "rule",
        "oauth",
        "consent",
        "device",
        "ropc",
    ],
    "detection": [
        "detect",
        "alert",
        "hunt",
        "query",
        "signinlogs",
        "auditlogs",
        "aaduserriskevents",
        "suspicious",
        "anomalous",
        "risk",
    ],
    "response": [
        "revoke",
        "remove",
        "reset",
        "disable",
        "remediate",
        "contain",
        "conditional access",
        "mfa",
        "permission",
    ],
    "tools": [
        "powershell",
        "script",
        "cmdlet",
        "get-",
        "remove-",
        "export-csv",
        ".ps1",
    ],
}

QUERY_STARTS = (
    "AADUserRiskEvents",
    "SigninLogs",
    "AuditLogs",
    "OfficeActivity",
    "CloudAppEvents",
    "union ",
    "let ",
)

PROSE_SKIP_PREFIXES = (
    "|",
    "and ",
    "or ",
    "by ",
    "let ",
    "union ",
)


def render_compile_prompt(
    *,
    existing_page: str,
    source_revisions: list[dict[str, Any]],
    staleness_reasons: list[str],
    template: str,
) -> str:
    sources = "\n\n".join(
        f"## {revision['revision_id']}\n"
        f"Title: {revision.get('title')}\n"
        f"URL: {revision.get('url')}\n"
        f"Path: {revision.get('path')}"
        for revision in source_revisions
    )
    reasons = "\n".join(f"- {reason}" for reason in staleness_reasons) or "- Manual compile"
    return (
        f"{template.strip()}\n\n"
        "=== Existing Page ===\n"
        f"{existing_page.strip()}\n\n"
        "=== Source Revisions ===\n"
        f"{sources}\n\n"
        "=== Staleness Reasons ===\n"
        f"{reasons}\n"
    )


def dry_run_page(metadata: dict[str, Any], source_revisions: list[dict[str, Any]]) -> str:
    title = metadata.get("title") or metadata.get("slug") or "Untitled"
    lines = [
        f"# {title}",
        "",
        "## Executive Summary",
        "",
        "This page is ready for LLM compilation from the approved source revisions below.",
        "",
        "## Source Revisions",
        "",
    ]
    if not source_revisions:
        lines.append("No approved source revisions are currently attached.")
    else:
        for revision in source_revisions:
            lines.append(
                f"- `{revision['revision_id']}`: {revision.get('title')} "
                f"[src:{revision['revision_id']}]"
            )
    return "\n".join(lines).strip() + "\n"


def is_boilerplate(line: str, *, document_title: str | None = None) -> bool:
    stripped = line.strip()
    if len(stripped) < 45:
        return True
    if len(stripped) > 700:
        return True
    lowered = stripped.lower()
    if lowered.startswith(PROSE_SKIP_PREFIXES):
        return True
    if document_title and stripped.casefold() == document_title.casefold():
        return True
    return any(stripped.startswith(prefix) for prefix in BOILERPLATE_PREFIXES)


def candidate_lines(document: dict[str, Any]) -> list[tuple[int, str]]:
    lines: list[tuple[int, str]] = []
    for line_number, raw_line in enumerate(document["content"].splitlines(), start=1):
        line = " ".join(raw_line.split())
        if not line or is_boilerplate(line, document_title=str(document.get("title") or "")):
            continue
        if line.startswith(("#", "Source:", "Figure ", "Tags ", "Attack #")):
            continue
        lines.append((line_number, line))
    return lines


def score_line(line: str, terms: list[str], page_terms: list[str]) -> tuple[int, int]:
    lowered = line.lower()
    section_score = sum(2 for term in terms if term in lowered)
    page_score = sum(1 for term in page_terms if term in lowered)
    return section_score + page_score, section_score


def select_excerpts(
    documents: list[dict[str, Any]],
    *,
    section: str,
    page_terms: list[str],
    per_source: int = 3,
) -> list[tuple[str, str]]:
    terms = SECTION_TERMS[section]
    selected: list[tuple[str, str]] = []
    for document in documents:
        scored = [
            (*score_line(line, terms, page_terms), line_number, line)
            for line_number, line in candidate_lines(document)
        ]
        best = [
            item
            for item in sorted(scored, key=lambda item: (-item[0], item[2]))
            if item[0] > 0 and (section != "tools" or item[1] > 0)
        ]
        for _, _, _, line in best[:per_source]:
            selected.append((document["revision_id"], line))
    return selected


def extract_query_blocks(documents: list[dict[str, Any]], *, limit: int = 3) -> list[tuple[str, str]]:
    blocks: list[tuple[str, str]] = []
    for document in documents:
        lines = document["content"].splitlines()
        index = 0
        while index < len(lines):
            stripped = lines[index].strip()
            if not stripped.startswith(QUERY_STARTS):
                index += 1
                continue
            block = [stripped]
            cursor = index + 1
            while cursor < len(lines):
                next_line = lines[cursor].strip()
                if not next_line:
                    break
                if next_line.startswith(("|", "let ", "union ")) or "=" in next_line:
                    block.append(next_line)
                    cursor += 1
                    continue
                break
            if len(block) >= 2:
                blocks.append((document["revision_id"], "\n".join(block[:16])))
            if len(blocks) >= limit:
                return blocks
            index = max(cursor, index + 1)
    return blocks


def bullet_lines(excerpts: list[tuple[str, str]], *, fallback: str) -> list[str]:
    if not excerpts:
        return [fallback]
    return [f"- {line} [src:{revision_id}]" for revision_id, line in excerpts]


def extractive_page(metadata: dict[str, Any], documents: list[dict[str, Any]]) -> str:
    title = metadata.get("title") or metadata.get("slug") or "Untitled"
    page_terms = [str(term).lower() for term in metadata.get("topics") or []]
    summary = select_excerpts(documents, section="summary", page_terms=page_terms, per_source=2)
    tradecraft = select_excerpts(documents, section="tradecraft", page_terms=page_terms, per_source=3)
    detection = select_excerpts(documents, section="detection", page_terms=page_terms, per_source=2)
    response = select_excerpts(documents, section="response", page_terms=page_terms, per_source=2)
    tools = select_excerpts(documents, section="tools", page_terms=page_terms, per_source=2)
    query_blocks = extract_query_blocks(documents)

    lines = [f"# {title}", ""]
    lines.extend(["## Executive Summary", ""])
    lines.extend(
        bullet_lines(
            summary,
            fallback="No approved source excerpts matched this section yet.",
        )
    )
    lines.extend(["", "## Tradecraft", ""])
    lines.extend(
        bullet_lines(
            tradecraft,
            fallback="No approved source excerpts matched this section yet.",
        )
    )
    lines.extend(["", "## Detection Opportunities", ""])
    lines.extend(
        bullet_lines(
            detection,
            fallback="No approved detection excerpts matched this section yet.",
        )
    )
    if query_blocks:
        lines.extend(["", "### Extracted Query Fragments", ""])
        for revision_id, query in query_blocks:
            lines.extend(["```kql", query, "```", f"Source: [src:{revision_id}]", ""])
    lines.extend(["## Response Checklist", ""])
    lines.extend(
        bullet_lines(
            response,
            fallback="No approved response excerpts matched this section yet.",
        )
    )
    lines.extend(["", "## Tooling And Commands", ""])
    lines.extend(
        bullet_lines(
            tools,
            fallback="No approved tool or command excerpts matched this section yet.",
        )
    )
    lines.extend(["", "## Source Notes", ""])
    if documents:
        for document in documents:
            lines.append(
                f"- `{document['revision_id']}`: {document['title']} [src:{document['revision_id']}]"
            )
    else:
        lines.append("No approved source revisions are attached to this page.")
    return "\n".join(lines).strip() + "\n"


def compile_page(
    *,
    page_path: Path,
    registry_path: Path,
    prompt_path: Path,
    quality_prompt_path: Path | None = None,
    provider: LLMProvider | None = None,
    staleness_reasons: list[str] | None = None,
    quality_review: bool = True,
) -> str:
    metadata, existing_content = read_markdown_metadata(page_path)
    source_index = build_source_index(registry_path)["revisions"]
    source_revisions = [
        source_index[revision_id]
        | {"revision_id": revision_id}
        for revision_id in metadata.get("source_revisions", [])
        if revision_id in source_index
    ]
    llm_provider = provider or provider_from_name("dry-run")
    template = read_text(prompt_path)
    prompt = render_compile_prompt(
        existing_page=existing_content,
        source_revisions=source_revisions,
        staleness_reasons=staleness_reasons or [],
        template=template,
    )
    revision_ids = [revision["revision_id"] for revision in source_revisions]
    cards = extract_evidence_cards(
        registry_path=registry_path,
        revision_ids=revision_ids,
        page_topics=list(metadata.get("topics") or []),
    )
    context = PageContext(
        title=str(metadata.get("title") or metadata.get("slug") or "Untitled"),
        slug=str(metadata.get("slug") or page_path.stem),
        topics=list(metadata.get("topics") or []),
    )
    compiled = (
        synthesize_page(
            context=context,
            cards=cards,
            provider=llm_provider,
            prompt_template=template,
        )
        if cards
        else dry_run_page(metadata, source_revisions)
    )
    if quality_review:
        quality_template = (
            read_text(quality_prompt_path)
            if quality_prompt_path and quality_prompt_path.exists()
            else "Clean the generated Markdown page."
        )
        review = review_page_quality(
            markdown=compiled,
            provider=llm_provider,
            prompt_template=quality_template,
        )
        compiled = review.markdown

    metadata["last_compiled"] = utc_now_iso()
    metadata["staleness_inputs"] = staleness_reasons or []
    rendered = render_front_matter(metadata, compiled)
    write_text(page_path, rendered)
    return rendered


def compile_pages(
    *,
    wiki_dir: Path,
    registry_path: Path,
    prompt_path: Path,
    quality_prompt_path: Path | None = None,
    provider: LLMProvider | None = None,
    quality_review: bool = True,
) -> list[Path]:
    compiled: list[Path] = []
    for page_path in sorted(wiki_dir.rglob("*.md")):
        metadata, _ = read_markdown_metadata(page_path)
        if not metadata.get("source_revisions"):
            continue
        compile_page(
            page_path=page_path,
            registry_path=registry_path,
            prompt_path=prompt_path,
            quality_prompt_path=quality_prompt_path,
            provider=provider,
            quality_review=quality_review,
        )
        compiled.append(page_path)
    return compiled
