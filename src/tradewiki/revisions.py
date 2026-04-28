from __future__ import annotations

import hashlib
import re


def normalize_identifier(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return slug or "source"


def stable_id(value: str, *, length: int = 10) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:length]


def content_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def revision_id(source_id: str, normalized_content: str) -> str:
    digest = content_hash(normalized_content)[:12]
    return f"{normalize_identifier(source_id)}-{digest}"
