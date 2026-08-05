"""
Elle arastirilan kronik ariza kayitlari icin zorlayici giris formati.

NEDEN BU DOSYA VAR

NHTSA ve MOT hatlari otomatiktir; kaynak ve guven seviyesi kodun icinden
gelir, insan hatasi giremez. Ama Renault, Togg, Fiat Egea gibi bu
kaynaklarda olmayan araclar icin veri ELLE arastirilarak girilecek --
ve elle giris, veri kalitesinin en kolay bozuldugu yerdir.

Iki risk var:

  1. HUKUKI. Telif hakki olgulari korumaz, ANLATIMI korur. Bir makaleyi
     okuyup olguyu kendi cumlelerinizle yazmak serbesttir; cumleleri
     kopyalamak (ya da LLM'e yeniden yazdirmak) ihlaldir. Daha sinsi
     olani: tek bir kaynaktan sistematik cekme. Tek tek olgular serbest
     olsa bile bir veritabaninin onemli kismini almak ayrica ihlaldir
     (FSEK Ek m.8 -- veritabani yapimcisinin hakki).

     Bu yuzden asagidaki kural: her kayit EN AZ IKI BAGIMSIZ kaynak
     ister (ya da tek bir RESMI kaynak). Iki kaynak sarti hem olguyu
     guclendirir hem "tek yerden aldim" durumunu yapisal olarak
     engeller.

  2. SORUMLULUK. "X modelde Y arizasi var" bir sirketin urunu hakkinda
     olgusal iddiadir. Yanlissa ticari itibarin zedelenmesi gundeme
     gelir. Bu yuzden guven seviyesi KANIT SEVIYESIYLE tutarli olmak
     zorunda: iki forum gonderisi 'high' olamaz.

Dogrulayici bu kurallari tavsiye olarak degil, YUKLEME ENGELI olarak
uygular. Kurali hatirlamak zorunda kalmak, er ya da gec unutmak demektir.

KULLANIM

    seed/manual/*.json dosyalarina kayit yazin, sonra:

        python -m seed.load_manual --dry-run    # once dogrula
        python -m seed.load_manual
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from pathlib import Path
from typing import Any

MANUAL_DIR = Path(__file__).parent / "manual"


class SourceKind(str, Enum):
    """
    Kaynak turu -- kanit agirligini belirler.

    Sira onemli: OFFICIAL en agir, SOCIAL en hafif. Guven seviyesi
    kontrolu bu siralamaya gore yapilir.
    """

    # Yargi karari, bilirkisi raporu, resmi kurum bildirimi (TSE, bakanlik).
    # Turkiye'de mevzuat ve yargi kararlari FSEK m.31 uyarinca telif
    # korumasi disindadir -- hem en guvenilir hem en guvenli kaynak.
    OFFICIAL = "official"
    # Ureticinin kendi teknik servis bulteni ya da resmi aciklamasi.
    MANUFACTURER = "manufacturer"
    # Bagimsiz teknik inceleme, uzman yayin, meslek odasi raporu.
    TECHNICAL = "technical"
    # Kullanici forumu, sahip grubu, video yorumu. En hafif kanit:
    # tek kisinin deneyimi kronik ariza demek degildir.
    SOCIAL = "social"


@dataclass(frozen=True)
class Source:
    """
    Tek bir kaynak referansi.

    DIKKAT: `note` alanina kaynaktan METIN KOPYALAMAYIN. Buraya kaynagin
    NE OLDUGU yazilir ("Yargitay 13. HD, E.2019/1234"), ne DEDIGI degil.
    Olguyu kendi cumlelerinizle title/symptom alanlarina yazin.
    """

    kind: SourceKind
    # Kaynagin kimligi: dosya numarasi, yayin adi, forum adi. URL olabilir
    # ama zorunlu degil -- link curur, kunye kalir.
    reference: str
    # Erisim/dogrulama tarihi. Iddianin ne zaman dogrulandigini bilmek,
    # itiraz geldiginde kanitin kendisidir.
    accessed: date
    note: str = ""

    def __post_init__(self) -> None:
        if not self.reference.strip():
            raise ValueError("Kaynak referansı boş olamaz.")


@dataclass
class ManualRecord:
    brand: str
    model: str
    title: str
    symptom: str
    probable_cause: str
    sources: list[Source]
    engine_code: str | None = None
    year_from: int | None = None
    year_to: int | None = None
    estimated_cost_min_try: float | None = None
    estimated_cost_max_try: float | None = None
    # Girenin kendi degerlendirmesi; dogrulayici bunu kanitla karsilastirir
    # ve gerekirse REDDEDER (sessizce dusurmez -- sessiz duzeltme, yanlis
    # veriyi gorunmez kilar).
    confidence: str = "low"
    notes: str = ""


# --------------------------------------------------------------------------
# Kurallar
# --------------------------------------------------------------------------

# Bir kaydin yayinlanabilmesi icin gereken minimum kanit.
_HEAVY_KINDS = {SourceKind.OFFICIAL, SourceKind.MANUFACTURER}

# Guven seviyesi -> gereken kanit. Anahtar nokta: 'high' demek icin
# resmi/uretici kaynak SART. Uc forum gonderisi 'high' yapmaz; sayi
# kaliteyi ikame etmez.
_CONFIDENCE_REQUIREMENTS: dict[str, str] = {
    "high": "en az bir resmi (yargı/bilirkişi) ya da üretici kaynağı",
    "medium": "en az iki bağımsız kaynak ve en az biri teknik/üretici/resmi",
    "low": "en az iki bağımsız kaynak",
}

MIN_SYMPTOM_CHARS = 40
MIN_CAUSE_CHARS = 30


class ValidationError(Exception):
    """Kayit yayinlanamaz. Mesaj, girene ne yapmasi gerektigini soyler."""


@dataclass
class ValidationResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def validate(record: ManualRecord) -> ValidationResult:
    """
    Kaydi kurallara gore denetler.

    Hata (errors) -> yuklenmez. Uyari (warnings) -> yuklenir ama gorunur.
    """
    result = ValidationResult()

    # --- Kaynak sayisi ve bagimsizligi -------------------------------------
    if not record.sources:
        result.errors.append(
            "Kaynak yok. Her kayıt en az iki bağımsız kaynağa ya da bir resmi "
            "kaynağa dayanmalı — bu hem olguyu güçlendirir hem tek bir siteden "
            "sistematik kopyalamayı yapısal olarak engeller."
        )
        return result

    kinds = {s.kind for s in record.sources}
    references = [s.reference.strip().lower() for s in record.sources]

    if len(set(references)) != len(references):
        result.errors.append(
            "Aynı kaynak birden fazla kez sayılmış. İki kaynak demek, iki "
            "BAĞIMSIZ kaynak demek."
        )

    has_heavy = bool(kinds & _HEAVY_KINDS)
    if len(record.sources) < 2 and not has_heavy:
        result.errors.append(
            f"Tek kaynak var ({record.sources[0].kind.value}) ve resmi/üretici "
            "kaynağı değil. En az iki bağımsız kaynak gerekir."
        )

    # --- Guven seviyesi kanitla tutarli mi ---------------------------------
    if record.confidence not in _CONFIDENCE_REQUIREMENTS:
        result.errors.append(
            f"Geçersiz güven seviyesi: {record.confidence!r} "
            f"(beklenen: {', '.join(_CONFIDENCE_REQUIREMENTS)})"
        )
    elif record.confidence == "high" and not has_heavy:
        result.errors.append(
            "'high' güven için resmi (yargı kararı/bilirkişi) ya da üretici "
            "kaynağı şart. Forum ve inceleme sayısını artırmak bunu sağlamaz — "
            "sayı, kaliteyi ikame etmez."
        )
    elif record.confidence == "medium" and kinds == {SourceKind.SOCIAL}:
        result.errors.append(
            "'medium' güven için kaynakların en az biri teknik/üretici/resmi "
            "olmalı. Yalnızca kullanıcı beyanına dayanan kayıt 'low'dur."
        )

    # --- Icerik yeterliligi ------------------------------------------------
    if len(record.symptom.strip()) < MIN_SYMPTOM_CHARS:
        result.errors.append(
            f"Belirti çok kısa ({len(record.symptom.strip())} karakter). "
            f"Kullanıcının aracında tanıyabileceği kadar somut olmalı "
            f"(en az {MIN_SYMPTOM_CHARS})."
        )
    if len(record.probable_cause.strip()) < MIN_CAUSE_CHARS:
        result.errors.append(
            f"Olası neden çok kısa (en az {MIN_CAUSE_CHARS} karakter)."
        )

    # --- Maliyet tutarliligi -----------------------------------------------
    low, high = record.estimated_cost_min_try, record.estimated_cost_max_try
    if low is not None and high is not None and low > high:
        result.errors.append("Minimum maliyet maksimumdan büyük olamaz.")
    if (low is None) != (high is None):
        result.warnings.append(
            "Maliyet aralığının yalnızca bir ucu girilmiş; ikisi de boş "
            "bırakılabilir (rapor bunu 'bilinmiyor' olarak doğru işler)."
        )

    # --- Yil araligi -------------------------------------------------------
    if record.year_from and record.year_to and record.year_from > record.year_to:
        result.errors.append("year_from, year_to'dan büyük olamaz.")

    # --- Uyarilar ----------------------------------------------------------
    if kinds == {SourceKind.SOCIAL}:
        result.warnings.append(
            "Tüm kaynaklar kullanıcı beyanı. Kayıt 'low' güvenle girer; "
            "mümkünse teknik ya da resmi bir kaynakla destekleyin."
        )
    if not record.engine_code:
        result.warnings.append(
            "Motor kodu boş. Aynı modelin 1.6 dizeli ile 2.0 benzinlisi "
            "tamamen farklı arızalar yaşar; motor kodu rapor doğruluğunu "
            "belirgin artırır."
        )

    return result


def source_note_for(record: ManualRecord) -> str:
    """
    `source_note` alanina yazilacak atif metnini uretir.

    Kaynagin NE OLDUGUNU yazar, ne dedigini degil -- metin kopyalanmaz.
    Bu alan hem kullaniciya seffaflik saglar hem itiraz geldiginde
    bagimsiz arastirma yapildiginin kaydidir.
    """
    parts = [
        f"{s.kind.value}: {s.reference} ({s.accessed.isoformat()})"
        for s in sorted(record.sources, key=lambda s: s.kind.value)
    ]
    return "Bağımsız araştırma — " + "; ".join(parts)


# --------------------------------------------------------------------------
# Dosya okuma
# --------------------------------------------------------------------------


def _parse_source(raw: dict[str, Any], index: int) -> Source:
    try:
        kind = SourceKind(raw["kind"])
    except (KeyError, ValueError) as exc:
        valid = ", ".join(k.value for k in SourceKind)
        raise ValidationError(
            f"Kaynak #{index + 1}: geçersiz ya da eksik 'kind' "
            f"(geçerli: {valid})"
        ) from exc
    try:
        accessed = date.fromisoformat(raw["accessed"])
    except (KeyError, ValueError) as exc:
        raise ValidationError(
            f"Kaynak #{index + 1}: 'accessed' YYYY-AA-GG biçiminde olmalı."
        ) from exc
    try:
        return Source(
            kind=kind,
            reference=raw.get("reference", ""),
            accessed=accessed,
            note=raw.get("note", ""),
        )
    except ValueError as exc:
        raise ValidationError(f"Kaynak #{index + 1}: {exc}") from exc


def parse_record(raw: dict[str, Any]) -> ManualRecord:
    required = ("brand", "model", "title", "symptom", "probable_cause")
    missing = [key for key in required if not str(raw.get(key, "")).strip()]
    if missing:
        raise ValidationError(f"Zorunlu alanlar eksik: {', '.join(missing)}")

    sources = [
        _parse_source(item, index) for index, item in enumerate(raw.get("sources", []))
    ]

    return ManualRecord(
        brand=raw["brand"].strip(),
        model=raw["model"].strip(),
        title=raw["title"].strip(),
        symptom=raw["symptom"].strip(),
        probable_cause=raw["probable_cause"].strip(),
        sources=sources,
        engine_code=(raw.get("engine_code") or "").strip() or None,
        year_from=raw.get("year_from"),
        year_to=raw.get("year_to"),
        estimated_cost_min_try=raw.get("estimated_cost_min_try"),
        estimated_cost_max_try=raw.get("estimated_cost_max_try"),
        confidence=raw.get("confidence", "low"),
        notes=raw.get("notes", ""),
    )


def load_records(directory: Path = MANUAL_DIR) -> list[tuple[ManualRecord, ValidationResult]]:
    """
    Klasordeki tum JSON dosyalarini okur ve dogrular.

    Gecerli/gecersiz ayrimini CAGIRANA birakir -- burada sessizce
    filtrelemek, girenin hatasini gormesini engellerdi.
    """
    results: list[tuple[ManualRecord, ValidationResult]] = []
    for path in sorted(directory.glob("*.json")):
        # Alt cizgiyle baslayan dosyalar veri degil sablon/nottur
        # (_ORNEK.json gibi). Sablondaki uydurma kayitlarin veritabanina
        # sizmasi, gercek veriden ayirt edilemeyecegi icin en kotu sonuc.
        if path.name.startswith("_"):
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        items = payload if isinstance(payload, list) else [payload]
        for position, raw in enumerate(items):
            try:
                record = parse_record(raw)
            except ValidationError as exc:
                placeholder = ManualRecord(
                    brand=str(raw.get("brand", "?")),
                    model=str(raw.get("model", "?")),
                    title=str(raw.get("title", "?")),
                    symptom="",
                    probable_cause="",
                    sources=[],
                )
                result = ValidationResult(errors=[f"{path.name}[{position}]: {exc}"])
                results.append((placeholder, result))
                continue
            result = validate(record)
            result.errors = [f"{path.name}[{position}]: {e}" for e in result.errors]
            result.warnings = [f"{path.name}[{position}]: {w}" for w in result.warnings]
            results.append((record, result))
    return results
