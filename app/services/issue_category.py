"""
Kronik arıza kayıtlarını sistem kategorisine ayıran deterministik sınıflandırıcı.

Neden LLM değil: kategori, "Kullanan Bilir" tarzı kategori kırılımlı skorun
(motor 80, şanzıman 45, elektrik 90...) girdisidir. Bu skor her rapor
açılışında hesaplandığı için sınıflandırmanın (a) ücretsiz, (b) tekrarlanabilir
ve (c) test edilebilir olması gerekir. Anahtar kelime eşlemesi üçünü de
sağlar; LLM hiçbirini sağlamaz.

Sınıflandırma iki kaynaktan besleniyor:

1. NHTSA kökenli kayıtlarda `source_note` içinde bileşen adı geçer
   (ör. "bileşen 'POWER TRAIN'"). Bu, kaynağın kendi sınıflandırmasıdır --
   en güvenilir sinyal, önce buna bakılır.
2. Editoryel/topluluk kayıtlarında böyle bir alan yok; başlık + belirti +
   olası neden metni Türkçe anahtar kelimelerle taranır.

Hiçbiri tutmazsa OTHER döner -- bilinmeyeni "motor" varsayıp skoru
çarpıtmaktansa ayrı bir kovada tutmak daha dürüst.
"""
from __future__ import annotations

import enum
import re


class IssueCategory(str, enum.Enum):
    ENGINE = "engine"
    TRANSMISSION = "transmission"
    SUSPENSION = "suspension"
    ELECTRICAL = "electrical"
    BRAKES = "brakes"
    FUEL = "fuel"
    BODY = "body"
    OTHER = "other"


CATEGORY_LABELS_TR: dict[IssueCategory, str] = {
    IssueCategory.ENGINE: "Motor",
    IssueCategory.TRANSMISSION: "Şanzıman",
    IssueCategory.SUSPENSION: "Süspansiyon",
    IssueCategory.ELECTRICAL: "Elektrik",
    IssueCategory.BRAKES: "Fren",
    IssueCategory.FUEL: "Yakıt sistemi",
    IssueCategory.BODY: "Gövde / donanım",
    IssueCategory.OTHER: "Diğer",
}

# NHTSA bileşen adı -> kategori. Kaynak kendi sınıflandırmasını yaptığı için
# metin taramasından önce bu tabloya bakılır.
_NHTSA_COMPONENT_MAP: dict[str, IssueCategory] = {
    "ENGINE": IssueCategory.ENGINE,
    "ENGINE AND ENGINE COOLING": IssueCategory.ENGINE,
    "POWER TRAIN": IssueCategory.TRANSMISSION,
    "SUSPENSION": IssueCategory.SUSPENSION,
    "STEERING": IssueCategory.SUSPENSION,
    "WHEELS": IssueCategory.SUSPENSION,
    "ELECTRICAL SYSTEM": IssueCategory.ELECTRICAL,
    "EXTERIOR LIGHTING": IssueCategory.ELECTRICAL,
    "COMMUNICATION": IssueCategory.ELECTRICAL,
    "FORWARD COLLISION AVOIDANCE": IssueCategory.ELECTRICAL,
    "LANE DEPARTURE": IssueCategory.ELECTRICAL,
    "ELECTRONIC STABILITY CONTROL": IssueCategory.ELECTRICAL,
    "TRACTION CONTROL SYSTEM": IssueCategory.ELECTRICAL,
    "VEHICLE SPEED CONTROL": IssueCategory.ELECTRICAL,
    "AIR BAGS": IssueCategory.ELECTRICAL,
    "SERVICE BRAKES": IssueCategory.BRAKES,
    "PARKING BRAKE": IssueCategory.BRAKES,
    "FUEL SYSTEM, DIESEL": IssueCategory.FUEL,
    "FUEL SYSTEM, GASOLINE": IssueCategory.FUEL,
    "FUEL/PROPULSION SYSTEM": IssueCategory.FUEL,
    "HYBRID PROPULSION SYSTEM": IssueCategory.FUEL,
    "SEATS": IssueCategory.BODY,
    "SEAT BELTS": IssueCategory.BODY,
    "STRUCTURE": IssueCategory.BODY,
    "LATCHES/LOCKS/LINKAGES": IssueCategory.BODY,
    "EXTERIOR ACCESS": IssueCategory.BODY,
    "VISIBILITY": IssueCategory.BODY,
    "VISIBILITY/WIPER": IssueCategory.BODY,
    "EQUIPMENT": IssueCategory.BODY,
}

# Türkçe anahtar kelimeler.
#
# Eşleştirme "ilk tutan kazanır" değil, AĞIRLIKLI PUANLAMA ile yapılır
# (bkz. _category_from_text). Sebebi ölçülmüş bir hatadır: ilk-tutan
# yaklaşımında "Triger kayışı erken aşınma uyarısı" ve "Soğutma sistemi
# sızıntısı" kayıtları, açıklama metinlerinde "turbo" geçtiği için yakıt
# sistemine düşüyordu. Puanlamada başlıktaki eşleşme gövde metnindekinden
# ağır bastığı için bu kayıtlar doğru kategoriye (motor) oturuyor.
_KEYWORDS: list[tuple[IssueCategory, tuple[str, ...]]] = [
    (
        IssueCategory.TRANSMISSION,
        (
            "şanzıman", "sanziman", "vites", "debriyaj", "kavrama", "dsg", "dct",
            "cvt", "tiptronic", "otomatik şanzıman", "diferansiyel", "aktarma",
            "tork konvertör", "volan",
        ),
    ),
    (
        IssueCategory.BRAKES,
        ("fren", "abs", "balata", "kaliper", "fren diski", "el freni", "esp"),
    ),
    (
        IssueCategory.SUSPENSION,
        (
            "süspansiyon", "suspansiyon", "amortisör", "amortisor", "salıncak",
            "salincak", "rotil", "rot ", "burç", "burc", "direksiyon", "aks",
            "havalı süspansiyon", "denge çubuğu", "yürüyen aksam", "rulman",
        ),
    ),
    (
        IssueCategory.FUEL,
        (
            "enjektör", "enjektor", "yakıt pompası", "yakit pompasi", "common rail",
            "dpf", "egr", "turbo", "katalizör", "katalizor", "adblue", "scr",
            "yakıt filtresi", "emme manifoldu", "kurum", "karbüratör", "karburator",
            "enjeksiyon", "buji", "ateşleme", "atesleme", "lpg",
        ),
    ),
    (
        IssueCategory.ELECTRICAL,
        (
            "elektrik", "akü", "aku", "alternatör", "alternator", "sensör",
            "sensor", "kablo", "sigorta", "röle", "role", "ecu", "kontrol ünitesi",
            "yazılım", "yazilim", "multimedya", "gösterge", "gosterge", "far",
            "lamba", "marş", "mars", "immobilizer", "şarj", "sarj",
        ),
    ),
    (
        IssueCategory.ENGINE,
        (
            "motor", "triger", "zincir", "kayış", "kayis", "silindir", "piston",
            "supap", "külbütör", "kulbutor", "conta", "yağ", "yag", "soğutma",
            "sogutma", "termostat", "devirdaim", "su pompası", "radyatör",
            "radyator", "silindir kapağı", "segman", "krank", "eksantrik",
        ),
    ),
    (
        IssueCategory.BODY,
        (
            "kapı", "kapi", "bagaj", "cam", "silecek", "koltuk", "kilit",
            "boya", "pas", "korozyon", "tavan", "döşeme", "doseme", "ayna",
            "hava yastığı", "emniyet kemeri", "klima", "kaporta", "panel",
            "tampon", "menteşe", "mentese", "su sızdır", "su sizdir",
        ),
    ),
]

_NHTSA_COMPONENT_PATTERN = re.compile(r"bileşen\s+'([^']+)'", re.IGNORECASE)


def _category_from_source_note(source_note: str | None) -> IssueCategory | None:
    """NHTSA kayıtlarında source_note içine yazılmış bileşen adını okur."""
    if not source_note:
        return None
    match = _NHTSA_COMPONENT_PATTERN.search(source_note)
    if not match:
        return None
    return _NHTSA_COMPONENT_MAP.get(match.group(1).strip().upper())


# Alan ağırlıkları: başlık, kaydın ne hakkında olduğunu en iyi anlatan
# alandır. Belirti ve olası neden metinlerinde başka sistemlerin adı
# geçmesi olağandır ("turbo basıncı düşünce motor titriyor") ve bunlar
# kategoriyi belirlememeli.
_FIELD_WEIGHTS = {"title": 3, "symptom": 2, "cause": 1}

# Eşit puan durumunda hangi kategorinin kazanacağını belirleyen sıra.
# Daha spesifik/tanı koyucu sistemler önce gelir; "motor" en genel kova
# olduğu için sona yakın durur.
_TIE_BREAK_ORDER: list[IssueCategory] = [
    IssueCategory.TRANSMISSION,
    IssueCategory.BRAKES,
    IssueCategory.SUSPENSION,
    IssueCategory.FUEL,
    IssueCategory.ELECTRICAL,
    IssueCategory.ENGINE,
    IssueCategory.BODY,
]


def _category_from_text(title: str, symptom: str, probable_cause: str) -> IssueCategory:
    fields = (
        (title.casefold(), _FIELD_WEIGHTS["title"]),
        (symptom.casefold(), _FIELD_WEIGHTS["symptom"]),
        (probable_cause.casefold(), _FIELD_WEIGHTS["cause"]),
    )

    scores: dict[IssueCategory, int] = {}
    for category, keywords in _KEYWORDS:
        total = 0
        for text, weight in fields:
            # Bir alanda aynı kategoriden kaç farklı anahtar kelime geçtiği
            # sayılır -- "enjektör" ve "DPF" birlikte geçiyorsa bu, tek
            # kelimeye göre daha güçlü bir sinyaldir.
            hits = sum(1 for keyword in keywords if keyword in text)
            total += hits * weight
        if total:
            scores[category] = total

    if not scores:
        return IssueCategory.OTHER

    best = max(scores.values())
    winners = [c for c, s in scores.items() if s == best]
    if len(winners) == 1:
        return winners[0]
    for category in _TIE_BREAK_ORDER:
        if category in winners:
            return category
    return winners[0]


def categorize(
    title: str,
    symptom: str = "",
    probable_cause: str = "",
    source_note: str | None = None,
) -> IssueCategory:
    """
    Bir kronik arıza kaydını kategoriye ayırır.

    Önce kaynağın kendi sınıflandırmasına (NHTSA bileşeni), sonra ağırlıklı
    Türkçe anahtar kelime puanlamasına bakar. Hiçbiri tutmazsa OTHER döner.
    """
    from_source = _category_from_source_note(source_note)
    if from_source is not None:
        return from_source
    return _category_from_text(title, symptom, probable_cause)
