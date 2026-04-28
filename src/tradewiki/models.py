from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


def utc_now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class SourceRevision:
    source_id: str
    revision_id: str
    url: str
    title: str
    content_hash: str
    retrieved_at: str
    tags: list[str] = field(default_factory=list)
    path: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "revision_id": self.revision_id,
            "url": self.url,
            "title": self.title,
            "content_hash": self.content_hash,
            "retrieved_at": self.retrieved_at,
            "tags": self.tags,
            "path": self.path,
        }


@dataclass(frozen=True)
class SourceCandidate:
    id: str
    title: str
    url: str
    query_id: str
    tags: list[str]
    provider: str = "tavily"
    score: float = 0.0
    discovered_at: str = field(default_factory=utc_now_iso)
    rationale: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "url": self.url,
            "query_id": self.query_id,
            "tags": self.tags,
            "provider": self.provider,
            "score": round(self.score, 4),
            "discovered_at": self.discovered_at,
            "rationale": self.rationale,
        }
