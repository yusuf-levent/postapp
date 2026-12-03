"""Slayt metinleri üretimi (yalnızca doğrulanmış iddialardan)."""
from __future__ import annotations

import logging
import re

from app.llm import prompts
from app.llm.gemini import GeminiClient
from app.models import ClaimVerification, EduDeck, SlideDeck

log = logging.getLogger("tekno-pusula.slides")

MAX_TITLE = 60
MAX_BODY = 280

# Doğrulanmış iddia/alıntılarda yazıyla geçen sayıların rakam karşılıkları.
# Günlük dilde sayı dışında sık geçen kelimeler ('bir', 'on', 'altı', 'yüz', 'one') kasıtlı hariçtir.
_WORD_NUMBERS: dict[str, str] = {
    "iki": "2",
    "üç": "3",
    "uc": "3",
    "dört": "4",
    "dort": "4",
    "beş": "5",
    "bes": "5",
    "yedi": "7",
    "sekiz": "8",
    "dokuz": "9",
    "yirmi": "20",
    "otuz": "30",
    "kırk": "40",
    "kirk": "40",
    "elli": "50",
    "altmış": "60",
    "altmis": "60",
    "yetmiş": "70",
    "yetmis": "70",
    "seksen": "80",
    "doksan": "90",
    "two": "2",
    "twice": "2",
    "three": "3",
    "triple": "3",
    "four": "4",
    "five": "5",
    "six": "6",
    "seven": "7",
    "eight": "8",
    "nine": "9",
    "ten": "10",
    "eleven": "11",
    "twelve": "12",
    "fifteen": "15",
    "twenty": "20",
    "thirty": "30",
    "forty": "40",
    "fifty": "50",
    "sixty": "60",
    "seventy": "70",
    "eighty": "80",
    "ninety": "90",
    "hundred": "100",
    "thousand": "1000",
}


class ContentValidationError(ValueError):
    """Üretilen metin doğrulanmış iddiaları aşıyor."""


def generate_slides(
    llm: GeminiClient,
    verifications: list[ClaimVerification],
    source_names: list[str],
    *, feedback: str = "",
) -> SlideDeck:
    """Doğrulanmış iddialardan 6 slaytlık içerik üretir + son kontrol yapar."""
    claims_text = "\n".join(
        f"- {v.claim}\n" + "\n".join(f"  Kaynak kanıtı ({e.url}): {e.quote}" for e in v.evidence)
        for v in verifications if v.verdict == "supported"
    )
    prompt = prompts.SLIDES_PROMPT.format(
        claims=claims_text, source_names=", ".join(source_names)
    )
    if feedback:
        prompt += (
            "\nÖnceki taslakta şu anlatım/kalite sorunları bulundu:\n" + feedback
            + "\nKaynak kanıtlarını öncelikli kabul et. Farklı cihaz/kademe/model/sürüm adlarını açıkça ayır. "
              "Kaynakta doğru olan bir olguyu tersine çevirme. Yalnızca doğrulanmış bilgilerle taslağı yeniden yaz."
        )
    deck = llm.generate_structured(
        prompt, SlideDeck, system=prompts.CONTENT_SYSTEM, label="slides"
    )

    # Sınır kontrolü
    violations = _check_limits(deck)
    if violations:
        log.warning("Slayt limit aşımları: %s — kısaltma isteniyor", violations)
        deck = _shorten(llm, deck, violations)

    # Doğrulanmış iddia dışı bilgi kontrolü
    unverified = _find_unverified_numbers(deck, verifications)
    if unverified:
        log.warning("Doğrulanmamış bilgi tespit edildi — metin yeniden üretiliyor")
        prompt2 = (
            prompt
            + "\n\nÖNEMLİ: Önceki taslakta doğrulanmış iddialarda olmayan şu sayısal ifadeler vardı: "
            + ", ".join(unverified)
            + ". Bu sayıları KULLANMA; yalnızca aşağıdaki doğrulanmış iddialar ve kanıtlardaki bilgileri kullan, "
            "hiçbir rakam/isim/tarih ekleme:\n"
            + claims_text
        )
        deck = llm.generate_structured(
            prompt2, SlideDeck, system=prompts.CONTENT_SYSTEM, label="slides-retry"
        )
        violations = _check_limits(deck)
        if violations:
            deck = _shorten(llm, deck, violations)
    if _check_limits(deck) or not _content_only_uses_verified(deck, verifications):
        raise ContentValidationError("Slayt, kısaltma/yenileme sonrası doğrulanmış bilgi sınırını geçemedi.")
    return deck


def generate_edu_deck(llm: GeminiClient, claims_text: str, source_names: list[str], *, feedback: str = "") -> EduDeck:
    """Eğitim postu yapısı: kapak, problem, adım adım ipuçları, CTA."""
    prompt = (
        "Aşağıdaki doğrulanmış bilgilerle 6 slaytlık EĞİTİM/BİLGİ postu üret.\n\n"
        f"--- DOĞRULANMIŞ BİLGİLER ---\n{claims_text}\n\n"
        f"--- KAYNAKLAR ---\n{', '.join(source_names)}\n\n"
        "JSON yapısı: cover (category_label, title, subtitle, source_tags), "
        "problem (heading + 2 kart), steps (3 slayt, her biri heading + 2-3 kart, "
        "gerekiyorsa code_block — örnek kod/prompt), cta (question, reminder_line).\n"
        "Adım adım, pratik ve uygulanabilir olsun. Doğrulanmamış bilgi ekleme."
    )
    if feedback:
        prompt += "\nÖnceki taslağın sorunları (yalnızca kaynaklarla tutarlı düzelt):\n" + feedback
    return llm.generate_structured(
        prompt, EduDeck, system=prompts.CONTENT_SYSTEM, label="edu-slides"
    )


def _check_limits(deck: SlideDeck) -> list[str]:
    """Başlık ≤ 60, gövde ≤ 280 karakter kontrolü."""
    violations: list[str] = []
    if len(deck.cover.title) > MAX_TITLE:
        violations.append(f"cover.title: {len(deck.cover.title)}")
    for name, text in (
        ("cover.subtitle", deck.cover.subtitle),
        ("stat.stat_caption", deck.stat.stat_caption),
        ("stat.stat_quote", deck.stat.stat_quote),
        ("cta.question", deck.cta.question),
    ):
        if len(text) > MAX_BODY:
            violations.append(f"{name}: {len(text)}")
    for section_name, cards in (
        ("context", deck.context.cards),
        ("details", deck.details.cards),
        ("impact", deck.impact.cards),
    ):
        for i, card in enumerate(cards):
            if len(card.card_title) > 40:
                violations.append(f"{section_name}[{i}].card_title: {len(card.card_title)}")
            if len(card.card_body) > MAX_BODY:
                violations.append(f"{section_name}[{i}].card_body: {len(card.card_body)}")
    return violations


def _shorten(llm: GeminiClient, deck: SlideDeck, violations: list[str]) -> SlideDeck:
    """Limit aşan metinleri Gemini'ye kısalttırır (alt limitler korunur)."""
    problem_list = "\n".join(f"- {v}" for v in violations)
    prompt = (
        "Aşağıdaki slayt metinlerinde karakter limiti aşımları var. "
        "Metinleri anlamlı biçimde KISALT, hiçbir bilgi kaybı olmadan özleştir.\n\n"
        f"Aşımlar:\n{problem_list}\n\n"
        f"Mevcut JSON:\n{deck.model_dump_json()}\n\n"
        "Kurallar: cover.title ≤ 60 karakter, tüm gövde metinleri ≤ 280 karakter, "
        "card_title ≤ 40 karakter. Türkçe karakterler korunmalı."
    )
    try:
        return llm.generate_structured(
            prompt, SlideDeck, system=prompts.CONTENT_SYSTEM, label="slides-shorten"
        )
    except Exception as exc:
        log.error("Kısaltma başarısız, mevcut metin kullanılacak: %s", exc)
        return deck


def _number_variants(num_str: str) -> set[str]:
    """Bir sayısal ifadenin eşdeğer noktalama biçimlerini döndürür (0.39 ↔ 0,39, 2,000 ↔ 2.000 ↔ 2000)."""
    clean = num_str.lower().strip().strip("%").rstrip(".,")
    if not clean:
        return set()
    variants = {clean}
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", clean):
        variants.add(clean.replace(".", "").replace(",", ""))
        variants.add(clean.replace(",", "."))
        variants.add(clean.replace(".", ","))
    elif "." in clean and "," in clean:
        last_sep = "." if clean.rfind(".") > clean.rfind(",") else ","
        other_sep = "," if last_sep == "." else "."
        compact = clean.replace(other_sep, "")
        variants.add(compact)
        variants.add(compact.replace(last_sep, other_sep))
    elif "." in clean or "," in clean:
        variants.add(clean.replace(".", ","))
        variants.add(clean.replace(",", "."))
    elif clean.isdigit() and len(clean) >= 4:
        grouped = f"{int(clean):,}"
        variants.add(grouped)
        variants.add(grouped.replace(",", "."))
    return variants


def _find_unverified_numbers(
    deck: SlideDeck, verifications: list[ClaimVerification]
) -> list[str]:
    """Doğrulanmış iddia ve kanıt alıntılarında geçmeyen sayısal ifadeleri döndürür."""
    parts: list[str] = []
    for v in verifications:
        if v.verdict != "supported":
            continue
        parts.append(v.claim)
        for ev in v.evidence:
            if ev.quote:
                parts.append(ev.quote)
    verified_text = " ".join(parts).lower().replace("\u0307", "")

    verified_numbers: set[str] = set()
    for raw_num in re.findall(r"%?\d[\d.,]*%?", verified_text):
        verified_numbers.update(_number_variants(raw_num))
    for word in re.findall(r"[a-zçğıöşü]+", verified_text):
        if mapped := _WORD_NUMBERS.get(word):
            verified_numbers.add(mapped)

    unverified: list[str] = []
    for text in deck.all_text():
        for num in re.findall(r"%?\d[\d.,]*%?", text):
            variants = _number_variants(num)
            if not variants:
                continue
            if not (variants & verified_numbers):
                log.warning("Doğrulanmamış rakam: %r (metin: %r)", num, text[:60])
                if num not in unverified:
                    unverified.append(num)
    return unverified


def _content_only_uses_verified(
    deck: SlideDeck, verifications: list[ClaimVerification]
) -> bool:
    """Metinde doğrulanmış iddialarda olmayan sayı var mı? (kodla kontrol)"""
    return not _find_unverified_numbers(deck, verifications)
