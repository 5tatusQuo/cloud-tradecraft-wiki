from tradewiki.discovery.scoring import score_result


def test_scores_allowlisted_matching_candidate() -> None:
    candidate = score_result(
        {
            "title": "M365 AiTM phishing detection guidance",
            "url": "https://www.microsoft.com/security/blog/example",
            "score": 0.3,
            "content": "token-theft and phishing",
            "published_date": "2026-04-01",
        },
        query_id="aitm-phishing",
        query_tags=["aitm", "phishing", "token-theft"],
        allow_domains=["microsoft.com"],
        exclude_domains=[],
        existing_urls=set(),
        weights={
            "allow_domain_bonus": 0.35,
            "exact_topic_bonus": 0.25,
            "freshness_bonus": 0.15,
            "duplicate_penalty": 0.4,
        },
    )

    assert candidate is not None
    assert candidate.score == 1.0
    assert "allowlisted-domain" in candidate.rationale


def test_excludes_blocked_domain() -> None:
    candidate = score_result(
        {"title": "Repost", "url": "https://medium.com/example", "score": 0.9},
        query_id="aitm-phishing",
        query_tags=["aitm"],
        allow_domains=[],
        exclude_domains=["medium.com"],
        existing_urls=set(),
        weights={},
    )

    assert candidate is None
