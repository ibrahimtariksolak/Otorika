"""
UK MOT verisini Otorika kategorilerine ceviren eslemeler.

VERININ NE OLCTUGU -- once bunu netlestirmek gerekiyor:

MOT, Ingiltere'nin zorunlu yillik yol guvenligi muayenesidir. DVSA'nin
resmi bilesen agacinda (dft_item_group_extract.csv) binek arac icin
YALNIZCA su ust bolumler vardir:

    Lamps, Reflectors and Electrical Equipment
    Steering
    Suspension
    Brakes
    Tyres
    Road Wheels
    Seat Belts and Supplementary Restraint Systems
    Body, Structure and General Items
    Exhaust, Fuel and Emissions
    Driver's View of the Road
    Registration Plates and VIN
    Towbars

DIKKAT: Bu listede MOTOR ve SANZIMAN YOK. MOT bir guvenilirlik testi degil,
yol guvenligi testidir; motor ici asinmayi ya da otomatik sanzimanin
sarsmasini hic olcmez. Dolayisiyla bu hattan gelen veriyle "motor skoru"
uretmek, olculmemis bir seyi olculmus gibi gostermek olur.

Bu yuzden MOT_UNCOVERED_CATEGORIES asagida acikca tanimlanmistir ve
arayuz "bu kategoride muayene verisi yok" diyebilmelidir.
"""
from __future__ import annotations

from app.services.issue_category import IssueCategory
from seed.tr_market import mot_brand_map

# UK MOT marka adi -> Otorika marka adi. Tek dogruluk kaynagi tr_market.
BRAND_MAP: dict[str, str] = mot_brand_map()


# MOT ust bolum adi -> Otorika kategorisi.
#
# Esleme kararlarinin gerekcesi:
#   Steering -> SUSPENSION : Otorika'nun SUSPENSION kategorisi direksiyonu da
#       kapsiyor (bkz. vehicle_report_service._SAFETY_WEIGHT yorumu).
#   Road Wheels -> SUSPENSION : jant catlagi/deformasyonu yuruyen aksam
#       sorunudur, kaporta degil.
#   Seat Belts / Driver's View -> BODY : govde/donanim kovasi.
#   Exhaust, Fuel and Emissions -> FUEL : DPF/EGR/katalizor buraya duser.
SECTION_TO_CATEGORY: dict[str, IssueCategory] = {
    "Lamps, Reflectors and Electrical Equipment": IssueCategory.ELECTRICAL,
    "Steering": IssueCategory.SUSPENSION,
    "Suspension": IssueCategory.SUSPENSION,
    "Brakes": IssueCategory.BRAKES,
    "Road Wheels": IssueCategory.SUSPENSION,
    "Seat Belts and Supplementary Restraint Systems": IssueCategory.BODY,
    "Body, Structure and General Items": IssueCategory.BODY,
    "Exhaust, Fuel and Emissions": IssueCategory.FUEL,
    "Driver's View of the Road": IssueCategory.BODY,
}

# MOT'un olctugu ama BILEREK disladigimiz bolumler.
#
# Tyres / Towbars : lastik asinmasi ve romork baglantisi aracin modeliyle
#     degil, onceki sahibinin bakim aliskanligiyla ilgilidir. "Bu model
#     lastikten kaliyor" diye bir kronik ariza yoktur; veriye gurultu katar.
# Registration Plates and VIN : plaka okunakligi bir ariza degil.
# Items Not Tested : tanim geregi olcum yok.
EXCLUDED_SECTIONS: frozenset[str] = frozenset(
    {
        "Tyres",
        "Towbars",
        "Registration Plates and VIN",
        "Items Not Tested",
        "Vehicle",
    }
)

# MOT'un HIC olcmedigi Otorika kategorileri. Arayuz bu kategorilerde
# "muayene verisi yok" demeli -- 0 ariza orani gostermemeli, cunku 0 oran
# "hic ariza yok" anlamina gelir ve bu bir yalan olurdu.
#
# Tanim app katmanina TASINDI: bu bilgi artik yalnizca veri hattinda degil,
# calisma zamaninda da gerekiyor (rapor "bu veri motoru kapsamaz" diyor) ve
# `app/` katmani `seed/` katmanindan import etmez. Buradan yeniden disa
# aciliyor ki mevcut cagirici kod ve testler bozulmasin.
from app.services.inspection_stat_service import (  # noqa: E402,F401
    MOT_UNCOVERED_CATEGORIES,
)

# Ingiltere'de farkli isimle satilan modeller -> Turkiye adi.
# Opel/Vauxhall marka esleme dosyasinda cozuldu; buradakiler model adi farki.
MODEL_ALIASES: dict[tuple[str, str], str] = {
    # Fiat Tipo, Turkiye'de Egea. Pazarin en hacimli modellerinden biri.
    ("Fiat", "TIPO"): "Egea",
    # Vauxhall'in bazi modelleri Opel'de farkli adla satilir.
    ("Opel", "VIVA"): "Karl",
    ("Opel", "ADAM"): "Adam",
    # Toyota Auris, 2019'dan sonra Corolla adini aldi; TR'de de boyle.
    ("Toyota", "AURIS"): "Auris",
    # Citroen'in DS modelleri 2015'te ayri marka oldu; MOT eski kayitlarda
    # hala Citroen DS3 diye tutabiliyor.
    ("Citroen", "DS3"): "DS3",
    ("Citroen", "DS4"): "DS4",
    ("Citroen", "DS5"): "DS5",
}

# MOT model alani serbest metin ve cok gurultulu: "GOLF GT TDI 140",
# "ASTRA SRI CDTI 16V". Ilk kelime modeldir, kalani donanim/motor.
# Bu kelimeler model adinin parcasi DEGIL, donanim etiketidir.
TRIM_NOISE_WORDS: frozenset[str] = frozenset(
    {
        "SRI", "SE", "SXI", "GT", "GTI", "GTD", "TDI", "TSI", "HDI", "CDTI",
        "DCI", "CRDI", "BLUEHDI", "TDCI", "ECOFLEX", "BLUEMOTION", "AUTO",
        "MANUAL", "ESTATE", "HATCHBACK", "SALOON", "COUPE", "CONVERTIBLE",
        "16V", "8V", "DESIGN", "ACTIVE", "ELEGANCE", "SPORT", "TITANIUM",
        "ZETEC", "GHIA", "MATCH", "LIFE", "AMBIENTE", "COMFORT", "STYLE",
    }
)


def _is_numeric_token(word: str) -> bool:
    """
    "1.6", "2,0", "140", "1600" gibi jetonlar motor hacmi/beygirdir.

    Sadece `str.isdigit()` bakmak yetmez: en yaygin bicim olan "1.6"
    isdigit() testinden gecmez ve model adina yapisir ("Corolla 1.6").
    """
    return word.replace(".", "").replace(",", "").isdigit()


def normalize_model(brand: str, raw_model: str) -> str:
    """
    MOT'un serbest metin model alanindan model adini cikarir.

    "GOLF GT TDI 140" -> "Golf"
    "ASTRA SRI CDTI"  -> "Astra"
    "3 SERIES 320D"   -> "3 Series"

    Donanim kelimeleri atilir cunku ayni model onlarca donanim adiyla
    yaziliyor ve gruplanmazsa her biri ayri model gibi gorunup istatistigi
    anlamsiz kucuk parcalara boluyor.
    """
    words = [w for w in raw_model.strip().upper().split() if w]
    if not words:
        return ""

    kept: list[str] = []
    for word in words:
        if word in TRIM_NOISE_WORDS:
            break
        # Sayisal jeton (motor hacmi "1.6", beygir "140") model adinin
        # parcasi degil -- ama "3 SERIES" gibi durumlarda ILK kelime sayi
        # olabilir, o yuzden yalnizca en az bir kelime alindiysa kesiyoruz.
        if kept and _is_numeric_token(word):
            break
        kept.append(word)
        # Model adlari nadiren ikiden fazla kelimedir ("3 SERIES", "MODEL S").
        if len(kept) == 2:
            break

    base = " ".join(kept) if kept else words[0]

    # Alias'i once tam ada, sonra ilk kelimeye bak. "TIPO EASY" iki kelime
    # olarak alinir ama alias tablosunda "TIPO" ile kayitlidir; yalnizca tam
    # ada bakmak Egea eslemesini kacirir.
    for candidate in (base, kept[0] if kept else base):
        alias = MODEL_ALIASES.get((brand, candidate))
        if alias:
            return alias
    return base.title()
