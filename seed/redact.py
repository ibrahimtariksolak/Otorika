"""
Serbest metinden kisisel veri maskeleme.

NEDEN GEREKLI

NHTSA sikayet kayitlarinin CDESCR alani tuketicinin KENDI YAZDIGI serbest
metindir. NHTSA yapisal alanlari (ad, adres) ayri tutar ama serbest metne
yazilani filtrelemez. Gercek kayitlarda su tur ifadeler gecer:

    "I TOOK IT TO SMITH FORD IN AUSTIN, CALL ME AT 555-123-4567"
    "MY VIN IS 1G1ZT51806F109149"
    "CONTACT ME AT JOHN.DOE@EXAMPLE.COM"

Bu metin iki yerde risk yaratir:
  1. seed/nhtsa_grouped.json olarak diske yazilir. Bu dosya 2026-12-25'ten
     beri DEPOYA GIRMEZ (.gitignore): taramada "my name is <Ad Soyad>",
     "Mr. <Soyad>" biciminde 179 ad kalibi bulundu (gercek adlar burada
     ORNEK OLARAK BILE yazilmaz). Ad, regex ile guvenilir
     bicimde maskelenemez (kaliba uymayan ad kacar), bu yuzden ham metin
     yalnizca yerelde, NHTSA'dan yeniden uretilerek tutulur.
  2. LLM modunda (nhtsa_to_seed --mode llm) UCUNCU TARAFA, yurt disindaki
     bir servise gonderilir. KVKK acisindan bu bir yurt disi aktarimdir
     ve ham kisisel veri icin ayri sartlara tabidir.

Yapisal alanlari hic okumamak (bkz. nhtsa_bulk.py) gerekli ama YETERLI
degil; serbest metin de temizlenmeli.

NE YAPILABILIR, NE YAPILAMAZ -- durust sinir

Yuksek guvenle maskelenebilenler: e-posta, telefon, VIN, plaka, URL,
sokak adresi, kredi karti benzeri uzun sayilar. Bunlarin bicimi bellidir.

Maskelenemeyen: serbest metne gomulu KISI ADLARI. "TOOK IT TO MIKE" ile
"TOOK IT TO THE SHOP" arasindaki farki desen ile ayirmak mumkun degil;
denemek de "FORD"u ad sanip marka adini silmek gibi hatalar uretir.

Bu yuzden maskeleme tek basina yeterli sayilmaz: `--mode llm` kullanan
akista ayrica acik onay istenir (bkz. nhtsa_to_seed). Varsayilan sablon
modu sikayet metnini hic kullanmaz -- en guvenli yol zaten varsayilandir.
"""
from __future__ import annotations

import re

MASK = "[kaldırıldı]"

# --------------------------------------------------------------------------
# Desenler -- sira onemli: once uzun/spesifik olanlar
# --------------------------------------------------------------------------

_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    # E-posta
    ("eposta", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b", re.IGNORECASE)),
    # URL
    ("url", re.compile(r"\bhttps?://\S+|\bwww\.\S+", re.IGNORECASE)),
    # VIN: 17 karakter, I/O/Q harfleri VIN'de kullanilmaz. Bu kisitlama
    # rastgele 17 harfli kelimeleri yanlislikla maskelemeyi azaltir.
    ("vin", re.compile(r"\b[A-HJ-NPR-Z0-9]{17}\b")),
    # Telefon: ABD ve TR bicimleri.
    #   (555) 123-4567 / 555-123-4567 / 555.123.4567 / +1 555 123 4567
    #   0532 123 45 67 / +90 532 123 45 67
    (
        "telefon",
        re.compile(
            r"(?:\+?\d{1,3}[\s.-]?)?"          # ulke kodu (opsiyonel)
            r"(?:\(\d{3}\)|\b0?\d{3})"          # alan kodu
            r"[\s.-]?\d{3}[\s.-]?\d{2}[\s.-]?\d{2}\b"  # TR: 3-2-2
            r"|"
            r"(?:\+?\d{1,3}[\s.-]?)?"
            r"(?:\(\d{3}\)|\b\d{3})"
            r"[\s.-]?\d{3}[\s.-]?\d{4}\b"       # ABD: 3-4
        ),
    ),
    # Sokak adresi: "1234 MAIN ST", "56 OAK AVENUE"
    (
        "adres",
        re.compile(
            r"\b\d{1,6}\s+[A-Za-zÇĞİÖŞÜçğıöşü.'-]+(?:\s+[A-Za-zÇĞİÖŞÜçğıöşü.'-]+){0,3}\s+"
            r"(?:ST|STREET|AVE|AVENUE|RD|ROAD|BLVD|BOULEVARD|LN|LANE|DR|DRIVE|"
            r"CT|COURT|PL|PLACE|HWY|HIGHWAY|PKWY|PARKWAY|"
            # Turkce yer adlari cekim eki alir: "CADDESI", "SOKAGI",
            # "MAHALLESI", "BULVARI". Eki opsiyonel biraktik ki hem
            # "CADDE" hem "CADDESI" tutsun.
            r"SOKAK|SOKAĞI|SOKAGI|SOK|CADDESİ|CADDESI|CADDE|CAD|"
            r"MAHALLESİ|MAHALLESI|MAHALLE|MAH|BULVARI|BULVAR|BLV)\b\.?",
            re.IGNORECASE,
        ),
    ),
    # ABD plakasi bicimi degisken; TR plakasi belirgin: 34 ABC 123
    ("plaka", re.compile(r"\b(?:0[1-9]|[1-7]\d|8[01])\s?[A-Z]{1,3}\s?\d{2,4}\b")),
    # 13-19 haneli sayi dizisi (kart/hesap numarasi olabilir).
    ("uzun_numara", re.compile(r"\b\d[\d\s-]{11,21}\d\b")),
)


def redact_free_text(text: str) -> str:
    """
    Serbest metindeki yuksek guvenli kisisel veri desenlerini maskeler.

    Kisi adlarini KALDIRAMAZ -- bkz. modul basligindaki durust sinir notu.
    """
    if not text:
        return text
    cleaned = text
    for _name, pattern in _PATTERNS:
        cleaned = pattern.sub(MASK, cleaned)
    return cleaned


def redaction_report(text: str) -> dict[str, int]:
    """
    Hangi turden kac eslesme bulundugunu dondurur.

    Hattin ne kadar veri maskeledigini gormek icin; sifir donerse ya metin
    temizdir ya da desen tutmuyordur -- ikincisi sessiz basarisizliktir ve
    gorulebilir olmalidir.
    """
    return {name: len(pattern.findall(text or "")) for name, pattern in _PATTERNS}
