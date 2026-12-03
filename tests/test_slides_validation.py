"""Slayt doğrulama (rakam/kanıt tutarlılığı) testleri."""
from __future__ import annotations

from unittest.mock import Mock

import pytest

from app.models import ClaimVerification, Evidence, SlideDeck
from app.render.sample import sample_deck
from app.write.slides import (
    ContentValidationError,
    _content_only_uses_verified,
    generate_slides,
)


def _deck_with_stat(big_stat: str, caption: str = "Hız artışı") -> SlideDeck:
    raw = sample_deck()
    raw["cover"]["title"] = "Gemini Live Hızlandı"
    raw["cover"]["subtitle"] = "Yeni ses modeli yayında"
    raw["context"]["heading"] = "Öne çıkanlar"
    raw["context"]["cards"] = [
        {"card_title": "Ses modeli", "card_body": "Yeni model daha hızlı yanıt veriyor."},
        {"card_title": "Çeviri", "card_body": "Canlı çeviri bekleme süresi kısaldı."},
    ]
    raw["stat"]["big_stat"] = big_stat
    raw["stat"]["stat_caption"] = caption
    raw["stat"]["stat_quote"] = "Kaynak açıklaması"
    raw["details"]["heading"] = "Detaylar"
    raw["details"]["cards"] = [
        {"card_title": "Gözlükler", "card_body": "Akıllı gözlüklerle entegre çalışıyor."},
    ]
    raw["impact"]["heading"] = "Etki"
    raw["impact"]["cards"] = [
        {"card_title": "Geliştiriciler", "card_body": "Yeni ses seçenekleri sunuluyor."},
    ]
    raw["cta"]["question"] = "Sizce sesli yapay zeka günlük kullanıma hazır mı?"
    return SlideDeck.model_validate(raw)


def test_accepts_numbers_from_verified_evidence_quotes_and_word_numbers():
    verifications = [
        ClaimVerification(
            claim="Google, onceki nesle gore uc kat daha hizli yanit verebilen Gemini 4 Live modelini duyurdu.",
            verdict="supported",
            evidence=[
                Evidence(
                    url="https://example.com/999999/article",
                    quote="Gemini 4 Live: Cuts time to first audio by over 3x compared to Gemini 3.8 Live, dropping latency to 0.39 seconds.",
                )
            ],
        ),
        ClaimVerification(
            claim="Gelistiriciler icin 2.000'den fazla hazir ses secenegi sunuluyor.",
            verdict="supported",
            evidence=[
                Evidence(
                    url="https://example.com/888888/voices",
                    quote="More than 2,000 preset voices are available.",
                )
            ],
        ),
    ]

    assert _content_only_uses_verified(_deck_with_stat("0.39 sn", "İlk yanıt gecikmesi 0,39 saniye"), verifications)
    assert _content_only_uses_verified(_deck_with_stat("3 KAT", "Önceki nesle göre 3 kat daha hızlı"), verifications)
    assert _content_only_uses_verified(_deck_with_stat("2,000+", "2000'den fazla hazır ses"), verifications)
    assert _content_only_uses_verified(_deck_with_stat("3,8", "Gemini 3.8 Live ile kıyaslandı"), verifications)


def test_rejects_hallucinated_numbers_and_ignores_urls_or_unverified_claims():
    verifications = [
        ClaimVerification(
            claim="Google, onceki nesle gore uc kat daha hizli model duyurdu.",
            verdict="supported",
            evidence=[
                Evidence(
                    url="https://example.com/1048977/launch",
                    quote="dropping latency to 0.39 seconds.",
                )
            ],
        ),
        ClaimVerification(
            claim="Bu iddia 750 milyon dolar tutarindadir.",
            verdict="not_found",
            evidence=[Evidence(url="https://example.com/x", quote="750 million")],
        ),
    ]

    # Uydurma rakam reddedilmeli
    assert not _content_only_uses_verified(_deck_with_stat("5 KAT"), verifications)
    assert not _content_only_uses_verified(_deck_with_stat("0.50 sn"), verifications)
    # URL'deki rastgele makale ID'si kanıt sayılmamalı
    assert not _content_only_uses_verified(_deck_with_stat("1048977"), verifications)
    # not_found iddiadaki sayı kabul edilmemeli
    assert not _content_only_uses_verified(_deck_with_stat("750 MİLYON"), verifications)
    # 'bir' gibi günlük kelimeler rastgele '1' sayısını doğrulamamalı
    assert not _content_only_uses_verified(_deck_with_stat("1 MİLYAR"), verifications)


def test_retry_prompt_lists_rejected_numbers_and_recovers():
    verifications = [
        ClaimVerification(
            claim="Model 10 Aralik'ta yayinlaniyor.",
            verdict="supported",
            evidence=[Evidence(url="https://example.com/a", quote="launching December 10.")],
        )
    ]
    bad_deck = _deck_with_stat("99 KAT")
    good_deck = _deck_with_stat("10 ARALIK")
    llm = Mock()
    llm.generate_structured.side_effect = [bad_deck, good_deck]

    result = generate_slides(llm, verifications, ["Example"])
    assert result.stat.big_stat == "10 ARALIK"
    assert llm.generate_structured.call_count == 2
    retry_prompt = llm.generate_structured.call_args_list[1].args[0]
    assert "99" in retry_prompt


def test_raises_validation_error_when_retry_still_hallucinates():
    verifications = [
        ClaimVerification(
            claim="Model 10 Aralik'ta yayinlaniyor.",
            verdict="supported",
            evidence=[Evidence(url="https://example.com/a", quote="launching December 10.")],
        )
    ]
    bad_deck = _deck_with_stat("99 KAT")
    llm = Mock()
    llm.generate_structured.side_effect = [bad_deck, bad_deck]

    with pytest.raises(ContentValidationError):
        generate_slides(llm, verifications, ["Example"])
