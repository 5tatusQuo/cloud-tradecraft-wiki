from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tradewiki.indexing import build_source_index
from tradewiki.io import read_text
from tradewiki.markdown import parse_front_matter

BOILERPLATE_PHRASES = (
    "skip to ",
    "was this page helpful",
    "your privacy choices",
    "table of contents",
    "download microsoft edge",
    "this browser is no longer supported",
    "get a demo",
    "contact sales",
    "cookie settings",
    "all rights reserved",
    "in this example",
    "or, to go directly",
    "assigning accounts only the minimum",
)

SECTION_KEYWORDS = {
    "summary": (
        "campaign",
        "attack",
        "compromise",
        "phishing",
        "token",
        "oauth",
        "consent",
        "session",
    ),
    "tradecraft": (
        "attacker",
        "stage",
        "phishing",
        "session",
        "cookie",
        "mfa",
        "inbox rule",
        "device code",
        "ropc",
        "persistence",
    ),
    "detection": (
        "detect",
        "alert",
        "hunt",
        "query",
        "signinlogs",
        "auditlogs",
        "suspicious",
        "anomalous",
        "risk",
    ),
    "response": (
        "revoke",
        "remove",
        "reset",
        "disable",
        "remediate",
        "contain",
        "conditional access",
        "permissions",
        "review",
    ),
    "tools": (
        "powershell",
        "script",
        "cmdlet",
        "export-csv",
        "get-",
        "remove-",
        ".ps1",
    ),
}

QUERY_START_RE = re.compile(
    r"^(let\s+|union\s+|AADUserRiskEvents|SigninLogs|AuditLogs|OfficeActivity|CloudAppEvents)",
    re.IGNORECASE,
)
COMMAND_RE = re.compile(r"(?i)(\b(?:Get|Remove|Connect|Export|Set)-[A-Za-z0-9]+\b|\.ps1\b)")
SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")


@dataclass(frozen=True)
class EvidenceCard:
    claim: str
    source_revision: str
    quote: str
    topic_tags: list[str]
    section_hint: str
    kql: str | None = None
    command: str | None = None
    source_title: str | None = None
    source_url: str | None = None

    def citation(self) -> str:
        return f"[src:{self.source_revision}]"

    def as_dict(self) -> dict[str, Any]:
        return {
            "claim": self.claim,
            "source_revision": self.source_revision,
            "quote": self.quote,
            "topic_tags": self.topic_tags,
            "section_hint": self.section_hint,
            "kql": self.kql,
            "command": self.command,
            "source_title": self.source_title,
            "source_url": self.source_url,
        }


@dataclass(frozen=True)
class SourceDocument:
    revision_id: str
    title: str
    url: str | None
    tags: list[str] = field(default_factory=list)
    content: str = ""


def source_path_for_revision(registry_path: Path, revision: dict[str, Any]) -> Path | None:
    raw_path = revision.get("path")
    if not raw_path:
        return None
    path = Path(raw_path)
    if path.is_absolute():
        return path
    return registry_path.parent.parent / path


def load_source_documents(
    *, registry_path: Path, revision_ids: list[str] | tuple[str, ...]
) -> list[SourceDocument]:
    source_index = build_source_index(registry_path)["revisions"]
    documents: list[SourceDocument] = []
    for revision_id in revision_ids:
        revision = source_index.get(revision_id)
        if not revision:
            continue
        path = source_path_for_revision(registry_path, revision)
        if not path or not path.exists():
            continue
        metadata, content = parse_front_matter(read_text(path))
        documents.append(
            SourceDocument(
                revision_id=revision_id,
                title=str(revision.get("title") or metadata.get("title") or revision_id),
                url=revision.get("url") or metadata.get("url"),
                tags=list(revision.get("tags") or []),
                content=content,
            )
        )
    return documents


def clean_line(line: str) -> str:
    return " ".join(line.replace("\u00a0", " ").split())


def is_noise(line: str, *, title: str = "") -> bool:
    cleaned = clean_line(line)
    lowered = cleaned.lower()
    if len(cleaned) < 55 or len(cleaned) > 520:
        return True
    if title and cleaned.casefold() == title.casefold():
        return True
    if cleaned.startswith(
        ("#", "Source:", "Figure ", "|", "and ", "or ", "by ", "Attack chain:", "Option ")
    ):
        return True
    if not cleaned.endswith((".", "?", "!")) and not COMMAND_RE.search(cleaned):
        return True
    return any(phrase in lowered for phrase in BOILERPLATE_PHRASES)


def sentence_candidates(document: SourceDocument) -> list[str]:
    candidates: list[str] = []
    for raw_line in document.content.splitlines():
        line = clean_line(raw_line)
        if is_noise(line, title=document.title):
            continue
        for sentence in SENTENCE_RE.split(line):
            sentence = clean_line(sentence)
            if not is_noise(sentence, title=document.title):
                candidates.append(sentence)
    return candidates


def section_hint_for(text: str) -> str:
    lowered = text.lower()
    scores = {
        section: sum(1 for keyword in keywords if keyword in lowered)
        for section, keywords in SECTION_KEYWORDS.items()
    }
    best_section, best_score = max(scores.items(), key=lambda item: item[1])
    return best_section if best_score else "summary"


def relevance_score(text: str, topics: list[str], section_hint: str) -> int:
    lowered = text.lower()
    topic_score = sum(2 for topic in topics if topic.lower().replace("-", " ") in lowered)
    section_score = sum(1 for keyword in SECTION_KEYWORDS[section_hint] if keyword in lowered)
    return topic_score + section_score


def concise_claim(sentence: str) -> str:
    sentence = sentence.strip()
    if len(sentence) <= 220:
        return sentence
    return sentence[:217].rsplit(" ", 1)[0].rstrip(",;:") + "."


def extract_kql_blocks(document: SourceDocument, *, limit: int = 4) -> list[str]:
    blocks: list[str] = []
    lines = [line.rstrip() for line in document.content.splitlines()]
    index = 0
    while index < len(lines):
        stripped = lines[index].strip()
        if not QUERY_START_RE.match(stripped):
            index += 1
            continue
        block = [stripped]
        index += 1
        while index < len(lines):
            current = lines[index].strip()
            if not current:
                break
            if current.startswith("|") or current.startswith(("let ", "union ")) or "=" in current:
                block.append(current)
                index += 1
                continue
            break
        if len(block) >= 2:
            blocks.append("\n".join(block[:24]))
        if len(blocks) >= limit:
            break
    return blocks


def extract_command(text: str) -> str | None:
    match = COMMAND_RE.search(text)
    return match.group(0) if match else None


def evidence_cards_for_document(
    document: SourceDocument,
    *,
    page_topics: list[str],
    per_section: int = 4,
) -> list[EvidenceCard]:
    candidates: list[tuple[int, str, str]] = []
    for sentence in sentence_candidates(document):
        hint = section_hint_for(sentence)
        score = relevance_score(sentence, page_topics, hint)
        if score > 0:
            candidates.append((score, hint, sentence))

    selected: list[EvidenceCard] = []
    section_counts: dict[str, int] = {}
    seen_claims: set[str] = set()
    for score, hint, sentence in sorted(candidates, key=lambda item: (-item[0], item[2])):
        if section_counts.get(hint, 0) >= per_section:
            continue
        claim = concise_claim(sentence)
        claim_key = claim.lower()
        if claim_key in seen_claims:
            continue
        seen_claims.add(claim_key)
        section_counts[hint] = section_counts.get(hint, 0) + 1
        selected.append(
            EvidenceCard(
                claim=claim,
                source_revision=document.revision_id,
                quote=sentence,
                topic_tags=document.tags,
                section_hint=hint,
                command=extract_command(sentence),
                source_title=document.title,
                source_url=document.url,
            )
        )

    for block in extract_kql_blocks(document):
        selected.append(
            EvidenceCard(
                claim="Source-provided detection query fragment.",
                source_revision=document.revision_id,
                quote=block,
                topic_tags=document.tags,
                section_hint="detection",
                kql=block,
                source_title=document.title,
                source_url=document.url,
            )
        )
    return selected


def extract_evidence_cards(
    *,
    registry_path: Path,
    revision_ids: list[str],
    page_topics: list[str],
) -> list[EvidenceCard]:
    cards: list[EvidenceCard] = []
    for document in load_source_documents(registry_path=registry_path, revision_ids=revision_ids):
        cards.extend(evidence_cards_for_document(document, page_topics=page_topics))
    return cards
