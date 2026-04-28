from __future__ import annotations

from urllib.parse import urlparse

from tradewiki.models import SourceCandidate, utc_now_iso
from tradewiki.revisions import stable_id


def candidate_id(url: str) -> str:
    return f"cand-{stable_id(url, length=12)}"


def host_matches(host: str, domain: str) -> bool:
    host = host.lower()
    domain = domain.lower()
    return host == domain or host.endswith(f".{domain}")


def score_result(
    result: dict,
    *,
    query_id: str,
    query_tags: list[str],
    allow_domains: list[str],
    exclude_domains: list[str],
    existing_urls: set[str],
    weights: dict,
) -> SourceCandidate | None:
    url = str(result.get("url", "")).strip()
    title = str(result.get("title", "")).strip() or url
    if not url:
        return None

    host = urlparse(url).hostname or ""
    if any(host_matches(host, domain) for domain in exclude_domains):
        return None

    score = float(result.get("score") or 0.0)
    score = min(max(score, 0.0), 1.0)
    rationale: list[str] = []

    if any(host_matches(host, domain) for domain in allow_domains):
        score += float(weights.get("allow_domain_bonus", 0.35))
        rationale.append("allowlisted-domain")

    haystack = f"{title} {result.get('content', '')}".lower()
    tag_hits = [tag for tag in query_tags if tag.replace("-", " ") in haystack or tag in haystack]
    if tag_hits:
        score += float(weights.get("exact_topic_bonus", 0.25))
        rationale.append(f"topic-match:{','.join(tag_hits)}")

    if url in existing_urls:
        score -= float(weights.get("duplicate_penalty", 0.4))
        rationale.append("duplicate-url")

    if result.get("published_date"):
        score += float(weights.get("freshness_bonus", 0.15))
        rationale.append("published-date-present")

    return SourceCandidate(
        id=candidate_id(url),
        title=title,
        url=url,
        query_id=query_id,
        tags=query_tags,
        score=max(0.0, min(score, 1.0)),
        discovered_at=utc_now_iso(),
        rationale=rationale,
    )
