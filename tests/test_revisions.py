from tradewiki.normalize import normalize_text
from tradewiki.revisions import revision_id


def test_revision_id_is_stable_for_normalized_content() -> None:
    first = revision_id("Microsoft AiTM Guidance", normalize_text("Hello   world\n\n"))
    second = revision_id("Microsoft AiTM Guidance", normalize_text("Hello world\n"))

    assert first == second
    assert first.startswith("microsoft-aitm-guidance-")
