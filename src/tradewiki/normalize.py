from __future__ import annotations

import re
from html import unescape


SCRIPT_STYLE_RE = re.compile(r"<(script|style).*?>.*?</\1>", re.IGNORECASE | re.DOTALL)
TAG_RE = re.compile(r"<[^>]+>")
WHITESPACE_RE = re.compile(r"[ \t]+")
BLANK_LINES_RE = re.compile(r"\n{3,}")


def normalize_text(raw: str) -> str:
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    text = SCRIPT_STYLE_RE.sub("", text)
    if "<" in text and ">" in text:
        text = TAG_RE.sub(" ", text)
    text = unescape(text)
    text = "\n".join(WHITESPACE_RE.sub(" ", line).strip() for line in text.split("\n"))
    text = BLANK_LINES_RE.sub("\n\n", text)
    return text.strip() + "\n" if text.strip() else ""


def normalized_markdown(title: str, url: str, content: str) -> str:
    body = normalize_text(content)
    heading = f"# {title.strip() or url}\n\n"
    source_line = f"Source: {url}\n\n" if url else ""
    if body.startswith("# "):
        return body
    return f"{heading}{source_line}{body}".strip() + "\n"
