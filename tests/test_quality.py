from tradewiki.llm import DryRunProvider
from tradewiki.quality import review_page_quality


def test_quality_review_removes_fluff_and_flags_missing_citation() -> None:
    review = review_page_quality(
        markdown="""# Page

## Executive Summary

- Do you suspect that you're experiencing problems with illicit consent grants right now? [src:one]
- Useful claim without citation.
""",
        provider=DryRunProvider(),
        prompt_template="Review.",
    )

    assert "Do you suspect" not in review.markdown
    assert not review.approved
    assert any("missing citation" in issue for issue in review.issues)
