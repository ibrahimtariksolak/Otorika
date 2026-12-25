"""
OBD-II arıza kodu (DTC) çözümleyici — tamamen deterministik, LLM yok.

Neden bu özellik değerli: kullanıcının "motordan ses geliyor" tarifi belirsiz
bir girdidir. `P0299` ise kesin bir girdidir. Arıza kodu, teşhis motorunun
girdi kalitesini doğrudan sıçratır ve semantik aramaya çok daha isabetli bir
sorgu metni verir.

Neden veri sorunu yok: DTC kod yapısı SAE J2012 ile standartlaştırılmıştır ve
kamuya açıktır. Kodun kendisi anlamını taşır:

    P 0 3 01
    │ │ │ └── belirli arıza (silindir 1 tekleme)
    │ │ └──── alt sistem (ateşleme sistemi)
    │ └────── 0 = jenerik (tüm üreticiler), 1 = üreticiye özel
    └──────── sistem ailesi: P powertrain, B body, C chassis, U network

Bu yüzden sözlükte olmayan bir kod için bile yapısal bir açıklama
üretilebilir ("üreticiye özel şanzıman kodu") -- "bilmiyorum" demek yerine
kullanıcıya gerçekten yardımcı olan bir cevap.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from app.services.dtc_dictionary import KNOWN
from app.services.issue_category import IssueCategory

DTC_PATTERN = re.compile(r"^([PBCU])([0-3])([0-9A-F])([0-9A-F]{2})$", re.IGNORECASE)

_SYSTEM_LABELS = {
    "P": "Motor ve aktarma organları (Powertrain)",
    "B": "Gövde ve konfor sistemleri (Body)",
    "C": "Şasi sistemleri (Chassis)",
    "U": "Ağ / haberleşme (Network)",
}

_SYSTEM_CATEGORY = {
    "P": IssueCategory.ENGINE,
    "B": IssueCategory.BODY,
    "C": IssueCategory.SUSPENSION,
    "U": IssueCategory.ELECTRICAL,
}

# İkinci hane: 0 ve 2 jenerik (SAE tanımlı), 1 ve 3 üreticiye özel.
_GENERIC_DIGITS = {"0", "2"}

# P ailesi için üçüncü hane -> alt sistem. SAE J2012'nin standart ayrımı.
_P_SUBSYSTEMS = {
    "0": "Yakıt ve hava ölçümü / yardımcı emisyon kontrolü",
    "1": "Yakıt ve hava ölçümü",
    "2": "Yakıt ve hava ölçümü (enjektör devresi)",
    "3": "Ateşleme sistemi veya tekleme",
    "4": "Yardımcı emisyon kontrolü (EGR, katalizör, DPF)",
    "5": "Hız/rölanti kontrolü ve yardımcı girişler",
    "6": "Kontrol ünitesi ve çıkış devreleri",
    "7": "Şanzıman",
    "8": "Şanzıman",
    "9": "Şanzıman / sürüş kontrolü",
    "A": "Hibrit tahrik sistemi",
    "B": "Hibrit tahrik sistemi",
    "C": "Hibrit tahrik sistemi",
}

# Alt sisteme göre kategori -- P kodları hepsi "motor" değildir, P07xx
# şanzıman kodudur ve raporda oraya düşmelidir.
_P_SUBSYSTEM_CATEGORY = {
    "0": IssueCategory.FUEL,
    "1": IssueCategory.FUEL,
    "2": IssueCategory.FUEL,
    "3": IssueCategory.ENGINE,
    "4": IssueCategory.FUEL,
    "5": IssueCategory.ENGINE,
    "6": IssueCategory.ELECTRICAL,
    "7": IssueCategory.TRANSMISSION,
    "8": IssueCategory.TRANSMISSION,
    "9": IssueCategory.TRANSMISSION,
    "A": IssueCategory.FUEL,
    "B": IssueCategory.FUEL,
    "C": IssueCategory.FUEL,
}


@dataclass
class DtcInfo:
    code: str
    system: str
    system_label: str
    is_generic: bool
    subsystem_label: str
    title: str
    description: str
    urgency: str  # low | medium | high
    category: str
    # Sözlükte birebir karşılığı var mı, yoksa yapısal olarak mı çözüldü.
    # Arayüz bunu göstererek "tahmin" ile "bilinen kod"u ayırt eder.
    is_known: bool
    common_causes: list[str]


def normalize_code(raw: str) -> str:
    """Girdiyi standart forma çevirir: boşluk/tire temizler, büyük harfe alır."""
    return re.sub(r"[\s\-_.]+", "", raw or "").upper()


def lookup(raw_code: str) -> DtcInfo | None:
    """
    Bir DTC kodunu çözümler. Geçersiz formatta None döner.

    Sözlükte kod yoksa bile yapısal çözümleme yapılır: kodun kendisi
    sistem ailesini, jenerik/üreticiye özel olduğunu ve alt sistemi
    taşır (bkz. modül açıklaması).
    """
    code = normalize_code(raw_code)
    match = DTC_PATTERN.match(code)
    if not match:
        return None

    system, second, third, _rest = (g.upper() for g in match.groups())
    is_generic = second in _GENERIC_DIGITS

    known = KNOWN.get(code)

    if system == "P":
        subsystem_label = _P_SUBSYSTEMS.get(third, "Tanımsız alt sistem")
        fallback_category = _P_SUBSYSTEM_CATEGORY.get(third, IssueCategory.ENGINE)
    else:
        subsystem_label = _SYSTEM_LABELS[system]
        fallback_category = _SYSTEM_CATEGORY[system]

    if known is not None:
        category = known.category or fallback_category
        return DtcInfo(
            code=code,
            system=system,
            system_label=_SYSTEM_LABELS[system],
            is_generic=is_generic,
            subsystem_label=subsystem_label,
            title=known.title,
            description=known.description,
            urgency=known.urgency,
            category=category.value,
            is_known=True,
            common_causes=list(known.causes),
        )

    # Sözlükte yok -- yapısal açıklama üret. "Bilmiyorum" demekten iyidir.
    scope = "jenerik (tüm markalarda aynı anlama gelir)" if is_generic else "üreticiye özel"
    return DtcInfo(
        code=code,
        system=system,
        system_label=_SYSTEM_LABELS[system],
        is_generic=is_generic,
        subsystem_label=subsystem_label,
        title=f"{subsystem_label} kaynaklı arıza",
        description=(
            f"{code}, {_SYSTEM_LABELS[system].lower()} ailesinde {scope} bir koddur ve "
            f"{subsystem_label.lower()} ile ilgilidir. Bu kodun ayrıntılı açıklaması "
            f"sözlüğümüzde yok; kesin anlamı için aracın marka özel servis "
            f"dokümanına bakılmalıdır."
        ),
        # Bilinmeyen kod için aciliyet uydurulmaz; orta seviyede bırakılır.
        urgency="medium",
        category=fallback_category.value,
        is_known=False,
        common_causes=[],
    )


def search_query_for(info: DtcInfo) -> str:
    """
    Kronik arıza veritabanında semantik arama için sorgu metni üretir.

    Kod + başlık + olası nedenler birleştirilir; böylece "P0299" gibi bir
    girdi, embedding aramasına anlamlı bir metin olarak gider.
    """
    parts = [info.title, info.subsystem_label, *info.common_causes]
    return ". ".join(part for part in parts if part)
