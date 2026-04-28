from __future__ import annotations

from dataclasses import dataclass, field

from tradewiki.citations import extract_citations
from tradewiki.llm import DryRunProvider, LLMProvider

FLUFF_PHRASES = (
    "this article explains",
    "do you suspect",
    "was this page helpful",
    "get a demo",
    "contact sales",
    "powered by",
    "download microsoft edge",
    "all rights reserved",
    "in my opinion",
)


@dataclass
class QualityReview:
    approved: bool
    markdown: str
    issues: list[str] = field(default_factory=list)


def line_has_substantive_claim(line: str) -> bool:
    stripped = line.strip()
    if not stripped or stripped.startswith(("#", "---", "```", "Source:")):
        return False
    if stripped.startswith("- `") and "Source Notes" not in stripped:
        return True
    return stripped.startswith("-") or stripped.endswith(".")


def clean_markdown(markdown: str, *, max_line_length: int = 260) -> tuple[str, list[str]]:
    issues: list[str] = []
    cleaned_lines: list[str] = []
    seen_claims: set[str] = set()
    in_fence = False

    for line in markdown.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            cleaned_lines.append(line)
            continue
        if in_fence:
            cleaned_lines.append(line)
            continue

        lowered = stripped.lower()
        if any(phrase in lowered for phrase in FLUFF_PHRASES):
            issues.append(f"removed-fluff:{stripped[:60]}")
            continue

        if line_has_substantive_claim(stripped):
            claim_key = stripped.split("[src:", 1)[0].lower().strip("- .")
            if claim_key in seen_claims:
                issues.append(f"removed-duplicate:{stripped[:60]}")
                continue
            seen_claims.add(claim_key)

        if len(stripped) > max_line_length and "[src:" in stripped:
            citation = "[src:" + stripped.rsplit("[src:", 1)[1]
            body = stripped.rsplit("[src:", 1)[0].strip()
            body = body[: max_line_length - len(citation) - 4].rsplit(" ", 1)[0].rstrip(",;:")
            prefix = "- " if stripped.startswith("-") else ""
            line = f"{prefix}{body}. {citation}"
            issues.append("shortened-long-line")

        cleaned_lines.append(line)

    return "\n".join(cleaned_lines).strip() + "\n", issues


def missing_citation_issues(markdown: str) -> list[str]:
    issues: list[str] = []
    in_fence = False
    for line_number, line in enumerate(markdown.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or not line_has_substantive_claim(stripped):
            continue
        if not extract_citations(stripped):
            issues.append(f"line {line_number}: missing citation")
    return issues


def render_quality_prompt(markdown: str, template: str) -> str:
    return f"{template.strip()}\n\nGenerated page:\n\n{markdown}"


def review_page_quality(
    *,
    markdown: str,
    provider: LLMProvider,
    prompt_template: str,
) -> QualityReview:
    reviewed = markdown
    if not isinstance(provider, DryRunProvider):
        reviewed = provider.complete(render_quality_prompt(markdown, prompt_template))

    cleaned, clean_issues = clean_markdown(reviewed)
    citation_issues = missing_citation_issues(cleaned)
    issues = clean_issues + citation_issues
    return QualityReview(approved=not citation_issues, markdown=cleaned, issues=issues)
