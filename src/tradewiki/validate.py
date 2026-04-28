from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from tradewiki.citations import extract_citations, has_placeholder_citation
from tradewiki.indexing import build_source_index, read_markdown_metadata
from tradewiki.quality import FLUFF_PHRASES, line_has_substantive_claim

WIKI_LINK_RE = re.compile(r"\]\(([^)]+\.md)\)")


@dataclass
class ValidationResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def add_error(self, message: str) -> None:
        self.errors.append(message)

    def add_warning(self, message: str) -> None:
        self.warnings.append(message)


REQUIRED_FRONT_MATTER = {"title", "slug", "topics", "source_revisions", "last_compiled", "staleness_inputs"}
MAX_STRICT_LINE_LENGTH = 320


def strict_quality_errors(path: Path, content: str) -> list[str]:
    errors: list[str] = []
    seen_claims: set[str] = set()
    in_fence = False
    fence_lines: list[str] = []

    for line_number, line in enumerate(content.splitlines(), start=1):
        stripped = line.strip()
        lowered = stripped.lower()
        if stripped.startswith("```"):
            if in_fence and fence_lines:
                query_body = "\n".join(fence_lines).strip()
                if query_body and "\n|" not in query_body and not query_body.lower().startswith("let "):
                    errors.append(f"{path}: incomplete KQL block ending near line {line_number}")
                fence_lines = []
            in_fence = not in_fence
            continue
        if in_fence:
            fence_lines.append(stripped)
            continue

        if any(phrase in lowered for phrase in FLUFF_PHRASES):
            errors.append(f"{path}: fluff phrase on line {line_number}: {stripped[:80]}")

        if line_has_substantive_claim(stripped):
            if not extract_citations(stripped):
                errors.append(f"{path}: uncited generated claim on line {line_number}")
            claim_key = stripped.split("[src:", 1)[0].lower().strip("- .")
            if claim_key in seen_claims:
                errors.append(f"{path}: duplicate claim on line {line_number}")
            seen_claims.add(claim_key)

        if len(stripped) > MAX_STRICT_LINE_LENGTH and extract_citations(stripped):
            errors.append(f"{path}: overlong generated line {line_number}")

    return errors


def validate_page(
    path: Path,
    *,
    known_revisions: set[str],
    wiki_root: Path,
    strict: bool = False,
) -> ValidationResult:
    result = ValidationResult()
    metadata, content = read_markdown_metadata(path)

    missing = sorted(REQUIRED_FRONT_MATTER - set(metadata))
    if missing:
        result.add_error(f"{path}: missing front matter keys: {', '.join(missing)}")

    source_revisions = set(metadata.get("source_revisions") or [])
    citations = set(extract_citations(content))
    unknown_citations = sorted(citations - known_revisions)
    if unknown_citations:
        result.add_error(f"{path}: unknown source citations: {', '.join(unknown_citations)}")

    unknown_front_matter_revisions = sorted(source_revisions - known_revisions)
    if unknown_front_matter_revisions:
        result.add_error(
            f"{path}: unknown front matter source revisions: "
            + ", ".join(unknown_front_matter_revisions)
        )

    if citations and not citations.issubset(source_revisions):
        missing_from_metadata = sorted(citations - source_revisions)
        result.add_error(
            f"{path}: cited revisions missing from front matter: "
            + ", ".join(missing_from_metadata)
        )

    if has_placeholder_citation(content):
        result.add_error(f"{path}: contains placeholder citation text")

    if content.count("```") % 2 != 0:
        result.add_error(f"{path}: unbalanced fenced code block")

    if strict:
        for error in strict_quality_errors(path, content):
            result.add_error(error)

    for link in WIKI_LINK_RE.findall(content):
        if link.startswith(("http://", "https://")):
            continue
        target = (path.parent / link).resolve()
        try:
            target.relative_to(wiki_root.resolve())
        except ValueError:
            result.add_error(f"{path}: wiki link escapes wiki root: {link}")
            continue
        if not target.exists():
            result.add_error(f"{path}: broken wiki link: {link}")

    return result


def validate_wiki(*, wiki_dir: Path, registry_path: Path, strict: bool = False) -> ValidationResult:
    aggregate = ValidationResult()
    known_revisions = set(build_source_index(registry_path)["revisions"])
    for path in sorted(wiki_dir.rglob("*.md")):
        page_result = validate_page(
            path,
            known_revisions=known_revisions,
            wiki_root=wiki_dir,
            strict=strict,
        )
        aggregate.errors.extend(page_result.errors)
        aggregate.warnings.extend(page_result.warnings)
    return aggregate
