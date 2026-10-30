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
from seed.nhtsa_config import canonical_model, is_canonicalized_brand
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
    # Ayni aracin kisaltilmis ya da farkli yazimlari. Birlesmezlerse her biri
    # ayri model sayilir ve istatistik parcalanir.
    ("Citroen", "C4 GRAND"): "Grand C4",
    ("Citroen", "C4 GR"): "Grand C4",
    ("Fiat", "500 L"): "500L",
    ("Fiat", "500 X"): "500X",
    ("Fiat", "GRAND PUNTO"): "Punto",
    ("Fiat", "GRANDE PUNTO"): "Punto",
    ("Ford", "FOCUS C-MAX"): "C-Max",
    ("Jeep", "G-CHEROKEE"): "Grand Cherokee",
    ("Land Rover", "R ROVER"): "Range Rover",
    ("Land Rover", "R ROVER EVOQUE"): "Range Rover Evoque",
    ("Land Rover", "R ROVER SPORT"): "Range Rover Sport",
    ("Mini", "JOHN COOPER"): "JCW",
    ("Nissan", "350 Z"): "350Z",
    ("Nissan", "370 Z"): "370Z",
    ("Opel", "G-LAND X"): "Grandland X",
    ("Renault", "G SCENIC"): "Grand Scenic",
    ("Renault", "MEGANE SCENIC"): "Scenic",
    ("Volkswagen", "MOVE UP"): "Up",
    ("Volkswagen", "TIGUAN ASPACE"): "Tiguan Allspace",
}

# MOT model alani serbest metin ve cok gurultulu: "GOLF GT TDI 140",
# "ASTRA SRI CDTI 16V". Eskiden donanim kelimeleri bir listeyle ayiklaniyor,
# listede olmayan ikinci kelime model adina yapisiyordu. Olculen sonuc: 759
# modelin 253'u iki kelimeliydi ve cogu donanimdi (Audi A3 S, Volvo Xc60
# R-Design, Transporter T28; ayni donanim Kuga St-Line / St-Ln / Stln diye
# ucu ayri model). Donanim adlari sinirsiz, bu yuzden liste hep eksik kalir.
#
# Kural ters cevrildi (seed/nhtsa_config.py MULTIWORD_MODELS ile ayni):
# ILK KELIME modeldir, adi GERCEKTEN cok kelimeli olanlar asagida acikca
# listelenir. "Prius Plus" gercek bir model, "Corolla Icon" degil -- bu
# ayrimi bir kural yapamaz, liste yapar. Liste 2023 verisindeki tum cok
# kelimeli adlar tek tek incelenerek cikarildi.
MULTIWORD_MODELS: dict[str, tuple[str, ...]] = {
    "Aston Martin": ("V8 VANTAGE",),
    "BMW": tuple(f"{n} SERIES" for n in range(1, 9)),
    "Citroen": ("C3 AIRCROSS", "C3 PICASSO", "C4 CACTUS", "C4 PICASSO", "C5 AIRCROSS",
                "GRAND C4", "C4 GRAND", "C4 GR"),
    "Fiat": ("500 L", "500 X", "GRAND PUNTO", "GRANDE PUNTO"),
    "Ford": ("FOCUS C-MAX", "GRAND C-MAX", "TOURNEO CONNECT", "TOURNEO CUSTOM",
             "TRANSIT CONNECT", "TRANSIT COURIER", "TRANSIT CUSTOM"),
    "Hyundai": ("SANTA FE",),
    "Jeep": ("GRAND CHEROKEE",),
    "Land Rover": ("DISCOVERY SPORT", "R ROVER EVOQUE", "R ROVER SPORT", "R ROVER",
                   "RANGE ROVER EVOQUE", "RANGE ROVER SPORT", "RANGE ROVER"),
    "Mazda": ("B SERIES",),
    "Mini": ("JOHN COOPER",),
    "Mitsubishi": ("ECLIPSE CROSS", "SHOGUN PININ", "SHOGUN SPORT", "SPACE STAR"),
    "Nissan": ("350 Z", "370 Z"),
    "Opel": ("CROSSLAND X", "G-LAND X", "GRANDLAND X"),
    "Renault": ("G SCENIC", "GRAND ESPACE", "GRAND MODUS", "GRAND SCENIC", "MEGANE SCENIC"),
    "Suzuki": ("GRAND VITARA",),
    "Tesla": ("MODEL 3", "MODEL S", "MODEL X", "MODEL Y"),
    "Toyota": ("COROLLA CROSS", "LAND CRUISER", "PRIUS PLUS", "URBAN CRUISER"),
    "Volkswagen": ("MOVE UP", "TIGUAN ALLSPACE", "TIGUAN ASPACE"),
}


def normalize_model(brand: str, raw_model: str) -> str:
    """
    MOT'un serbest metin model alanindan, secim agaciyla ayni model adini
    cikarir. Bos donerse kayit atlanir.

    "GOLF GT TDI 140" -> "Golf"
    "PRIUS PLUS ICON" -> "Prius Plus"
    "3 SERIES 320D"   -> "3 Serisi"
    "C220 CDI"        -> "C Serisi"

    Rapor modeli BIREBIR esler; ad agactakinden farkliysa veri var oldugu
    halde "muayene verisi yok" gorunur. BMW serileri ve Mercedes siniflarinin
    tamami bu yuzden gorunmuyordu (agacta "3 Serisi", burada "3 Series"/"320").
    Bu yuzden iki marka NHTSA hattiyla ayni canonical_model'dan geciyor.
    """
    # "A-CLASS" ile "A CLASS" ayni sey; canonical_model bosluklu bicimi taniyor.
    cleaned = " ".join(raw_model.strip().upper().replace("-CLASS", " CLASS").split())
    # DVSA bazen marka adini modele de yaziyor: "MINI COOPER S".
    prefix = brand.upper() + " "
    if cleaned.startswith(prefix):
        cleaned = cleaned[len(prefix):]
    if not cleaned or cleaned == "UNCLASSIFIED":
        return ""

    base = cleaned.split()[0]
    # Uzun eslesme once: "R ROVER EVOQUE", "R ROVER"dan once denenmeli.
    for known in sorted(MULTIWORD_MODELS.get(brand, ()), key=len, reverse=True):
        if cleaned == known or cleaned.startswith(known + " "):
            base = known
            break

    alias = MODEL_ALIASES.get((brand, base))
    if alias:
        return alias
    if is_canonicalized_brand(brand):
        return canonical_model(brand, base) or ""
    return base.title()
