"""
Serbest metin kişisel veri maskeleme testleri.

NHTSA şikayetlerinin `CDESCR` alanı tüketicinin kendi yazdığı metindir.
NHTSA yapısal alanları (ad, adres) ayrı tutar ama metne yazılanı
filtrelemez. Bu metin hem diske yazılıyor hem de LLM modunda yurt dışına
gönderiliyor -- yani maskeleme sessizce bozulursa kişisel veri sızar.

Aşağıdaki örnekler gerçek NHTSA kayıtlarının tipik biçimini taklit eder
(büyük harf, serbest anlatım).
"""
import pytest

from seed.redact import MASK, redact_free_text
from seed.nhtsa_bulk import build_groups


@pytest.mark.parametrize(
    "raw,leaked",
    [
        ("CONTACT ME AT JOHN.DOE@EXAMPLE.COM FOR DETAILS", "JOHN.DOE@EXAMPLE.COM"),
        ("CALL ME AT (555) 123-4567 ANYTIME", "(555) 123-4567"),
        ("MY NUMBER IS 555-123-4567", "555-123-4567"),
        ("TELEFONUM 0532 123 45 67", "0532 123 45 67"),
        ("THE VIN IS 1G1ZT51806F109149 AND IT FAILED", "1G1ZT51806F109149"),
        ("SEE HTTPS://EXAMPLE.COM/MY-CASE FOR PHOTOS", "HTTPS://EXAMPLE.COM/MY-CASE"),
        ("I LIVE AT 1234 MAIN STREET", "1234 MAIN STREET"),
        ("ADRESIM 45 ATATURK CADDESI", "45 ATATURK CADDESI"),
        ("PLAKA 34 ABC 123 ILE KAYITLI", "34 ABC 123"),
    ],
)
def test_identifiers_are_masked(raw, leaked):
    cleaned = redact_free_text(raw)
    assert leaked not in cleaned, f"maskelenmedi: {leaked}"
    assert MASK in cleaned


def test_technical_content_survives():
    """
    Maskeleme arıza anlatısını bozmamalı -- metnin teşhis değeri
    korunmalı. Aşırı agresif bir maske, veriyi kullanışsız yapar.
    """
    raw = (
        "AT 45000 MILES THE TRANSMISSION STARTED SLIPPING IN 3RD GEAR. "
        "THE DEALER REPLACED THE TORQUE CONVERTER UNDER WARRANTY. "
        "PROBLEM RETURNED AFTER 2000 MILES."
    )
    cleaned = redact_free_text(raw)
    assert "TRANSMISSION STARTED SLIPPING" in cleaned
    assert "TORQUE CONVERTER" in cleaned
    assert MASK not in cleaned, "temiz teknik metinde maske olmamalı"


def test_mileage_numbers_are_not_masked():
    """45000 mil gibi sayılar kişisel veri değil; maskelenirse veri bozulur."""
    assert redact_free_text("FAILED AT 45000 MILES") == "FAILED AT 45000 MILES"


def test_empty_input():
    assert redact_free_text("") == ""


def test_redaction_applies_in_bulk_pipeline(tmp_path):
    """
    Maskeleme hattın İÇİNDE olmalı, çağıranın hatırlamasına bırakılmamalı.

    Bu test, ham metnin diske yazılan çıktıya sızmadığını uçtan uca
    doğrular -- `redact_free_text` doğru çalışsa bile hatta bağlanmamışsa
    hiçbir işe yaramaz.
    """
    phone = "(555) 123-4567"
    vin = "1G1ZT51806F109149"

    def row(desc: str) -> str:
        fields = [""] * 51
        fields[3] = "TOYOTA"
        fields[4] = "COROLLA 1.8"
        fields[5] = "2018"
        fields[11] = "POWER TRAIN"
        fields[19] = desc
        fields[45] = "V"
        return "\t".join(fields)

    path = tmp_path / "FLAT_CMPL.txt"
    path.write_text(
        "\n".join(
            row(f"TRANSMISSION FAILED. CALL {phone}. VIN {vin}. NOTE {i}")
            for i in range(4)
        ),
        encoding="utf-8",
    )

    groups = build_groups(path, 2012, 2024, None, min_complaints=1)
    blob = repr(groups)

    assert phone not in blob, "telefon çıktıya sızdı"
    assert vin not in blob, "VIN çıktıya sızdı"
    assert "TRANSMISSION FAILED" in blob, "teknik içerik korunmalı"
