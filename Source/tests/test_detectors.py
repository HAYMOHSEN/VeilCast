import pytest

from veilcast.core.detectors import (
    CARD, EMAIL, IBAN, KEYWORD, PHONE, SECRET,
    DetectorOptions, detect, iban_checksum_ok, iban_valid, luhn_ok,
)


def cats(text, **kw):
    return [(m.category, m.text) for m in detect(text, DetectorOptions(**kw))]


@pytest.mark.parametrize("iban", [
    "GB82WEST12345698765432",
    "JO94CBJO0010000000000131000302",
    "SA0380000000608010167519",
    "DE89370400440532013000",
    "AE070331234567890123456",
])
def test_iban_checksums(iban):
    assert iban_checksum_ok(iban)
    assert iban_valid(iban)


def test_iban_spaced_with_trailing_words():
    found = cats("Please pay IBAN GB82 WEST 1234 5698 7654 32 before Friday")
    assert (IBAN, "GB82 WEST 1234 5698 7654 32") in found


def test_iban_wrong_length_for_country_rejected():
    assert not [c for c, _ in cats("ref GB82WEST1234569876 ok") if c == IBAN]


def test_iban_unknown_country_needs_checksum():
    assert not iban_valid("ZZ12345678901234567")


def test_iban_arabic_text_and_digits():
    text = "تحويل إلى الآيبان JO94CBJO0010000000000131000302 اليوم"
    assert (IBAN, "JO94CBJO0010000000000131000302") in cats(text)


@pytest.mark.parametrize("card", ["4111 1111 1111 1111", "5500-0000-0000-0004", "378282246310005"])
def test_cards(card):
    assert (CARD, card) in cats(f"card {card} exp 12/29")


def test_card_luhn_failure_ignored():
    assert not luhn_ok("1234567890123456")
    assert not [c for c, _ in cats("order 1234 5678 9012 3456") if c == CARD]


@pytest.mark.parametrize("phone", ["+962 79 123 4567", "0791234567", "050-123-4567", "(555) 123-4567", "00962791234567"])
def test_phones(phone):
    assert (PHONE, phone) in cats(f"call {phone} now")


def test_arabic_indic_phone():
    found = cats("اتصل على ٠٧٩١٢٣٤٥٦٧ شكراً")
    assert (PHONE, "٠٧٩١٢٣٤٥٦٧") in found


@pytest.mark.parametrize("text", ["2026-11-30", "Version 10.0.19041", "at 12:30", "price 0.25 JOD", "pi 3.14159265", "ID 1000000000"])
def test_not_phones(text):
    assert not [c for c, _ in cats(text) if c == PHONE], text


def test_emails():
    assert (EMAIL, "client@company.com") in cats("mail client@company.com today")
    assert (EMAIL, "name @ company.co.uk") in cats("write to name @ company.co.uk")


def test_secrets():
    assert (SECRET, "hunter22") in cats("Password: hunter22")
    assert (SECRET, "abc123XY") in cats("كلمة المرور: abc123XY")
    assert any(c == SECRET for c, _ in cats("key sk-proj-abcdefghijklmnopqrstuvwxyz123456"))
    assert any(c == SECRET for c, _ in cats("AKIAIOSFODNN7EXAMPLE"))


def test_keywords_arabic_variants_and_diacritics():
    found = cats("هذا مستند سرّي للغاية لشركة الأفق", keywords=["سري للغاية", "شركة الافق"])
    texts = [t for c, t in found if c == KEYWORD]
    assert "سرّي للغاية" in texts
    assert "شركة الأفق" in texts


def test_keyword_latin_word_boundary():
    assert not [c for c, _ in cats("Tibania is a place", keywords=["IBAN"]) if c == KEYWORD]
    assert (KEYWORD, "Project Falcon") in cats("Notes on project falcon".replace("project falcon", "Project Falcon"), keywords=["project falcon"])


def test_ignore_list():
    found = cats("support@jotech.com and boss@corp.com", ignore=["support@jotech.com"])
    assert (EMAIL, "boss@corp.com") in found
    assert not any(t == "support@jotech.com" for _, t in found)


def test_disabled_categories():
    text = "client@company.com +962 79 123 4567"
    assert cats(text, emails=False, phones=False) == []


def test_phone_inside_iban_is_not_double_reported():
    found = cats("GB82 WEST 1234 5698 7654 32")
    assert [c for c, _ in found] == [IBAN]


def test_empty():
    assert detect("") == []
    assert detect("   ") == []


def test_iban_country_misread_by_ocr_is_recovered_only_with_valid_checksum():
    assert (IBAN, "6882 WEST 1234 5698 7654 32") in cats("IBAN 6882 WEST 1234 5698 7654 32")
    # same shape but checksum wrong -> not an IBAN
    assert not [c for c, _ in cats("ref 6882 WEST 1234 5698 7654 33") if c == IBAN]
