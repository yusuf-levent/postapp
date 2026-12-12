from app import main
from app.common import x_weighted_length
from app.write.captions import _effective_length

# 2026-12-12 09:00: Python len() = 280 ama X emoji'yi 2 saydığı için 281 → Buffer reddetti.
FAILED_CAPTION = (
    "Google SynthID artık C2PA verilerini de destekliyor! 🤖 Görsel, video ve ses "
    "dosyalarındaki içerik kimlik bilgileri tek bir çatı altında taranabiliyor. OpenAI "
    "ve Apple gibi devlerin desteklediği bu adım, dijital içerik doğrulamada kritik bir "
    "gelişme. Kaynak: The Verge, Google Blog"
)


def test_x_counts_emoji_and_ellipsis_as_two_turkish_as_one():
    assert x_weighted_length("çşğıİöü") == 7
    assert x_weighted_length("🤖") == 2
    assert x_weighted_length("…") == 2
    assert x_weighted_length("bak https://example.com/" + "a" * 100) == 4 + 23


def test_failed_caption_is_detected_as_over_limit():
    assert len(FAILED_CAPTION) == 280
    assert _effective_length("x", FAILED_CAPTION) > 280


def test_format_caption_trims_x_to_weighted_limit_and_drops_hashtags():
    out = main._format_caption_text("x", FAILED_CAPTION, ["Google", "YapayZeka"])
    assert x_weighted_length(out) <= 280
    assert "#Google" not in out
    assert out.startswith("Google SynthID")


def test_short_x_caption_keeps_hashtags():
    out = main._format_caption_text("x", "Kısa haber 🚀", ["AI"])
    assert out == "Kısa haber 🚀\n\n#AI"
