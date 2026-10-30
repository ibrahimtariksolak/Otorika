"""
NHTSA verisini Otorika'nun Türkiye pazarı sözlüğüne çeviren eşleme tabloları.

Neden gerekli: NHTSA (ABD Karayolu Trafik Güvenliği İdaresi) verisi ABD
pazarına aittir. Aynı araç Türkiye'de çoğu zaman farklı bir isimle satılır
(Ford Escape = Kuga, Nissan Rogue = X-Trail gibi) ve bazı markalar ABD'de
hiç satılmaz (Dacia, Opel, Peugeot, Citroen, Skoda, Seat, Tofaş...).

Bu dosya üç şeyi tanımlar:
1. BRAND_MAP      : NHTSA'nın büyük harfli marka adı -> Otorika marka adı
2. MODEL_ALIASES  : (marka, ABD model adı) -> Türkiye model adı
3. COMPONENT_TR   : NHTSA bileşen kodu -> Türkçe karşılık (LLM'siz fallback)

BRAND_MAP'te olmayan markalar ingest sırasında tamamen atlanır -- yani
"Türkiye'de satılmayan Buick/GMC/Ram" gibi kayıtlar veritabanına hiç girmez.
"""
import re

from seed.tr_market import nhtsa_brand_map

# NHTSA'daki marka adı (upper-case) -> Otorika'daki marka adı.
#
# Liste artık burada elle tutulmuyor: Türkiye pazarı marka kaydı tek yerde
# (seed/tr_market.py) ve hangi markanın hangi kaynaktan doldurulabileceği
# orada gerekçesiyle duruyor. Burada yalnızca NHTSA'da karşılığı olanlar
# süzülür -- Renault/Peugeot/Opel gibi ABD'de satılmayanlar otomatik düşer.
BRAND_MAP: dict[str, str] = nhtsa_brand_map()

# ABD'de farklı isimle satılan modeller. Anahtar: (Otorika marka, ABD model adı)
# -- büyük/küçük harf duyarsız karşılaştırılır (bkz. normalize_model).
MODEL_ALIASES: dict[tuple[str, str], str] = {
    ("Ford", "ESCAPE"): "Kuga",
    ("Ford", "FUSION"): "Mondeo",
    ("Ford", "TRANSIT CONNECT"): "Courier",
    ("Nissan", "ROGUE"): "X-Trail",
    ("Nissan", "ROGUE SPORT"): "Qashqai",
    ("Nissan", "VERSA"): "Micra",
    ("Nissan", "FRONTIER"): "Navara",
    ("Kia", "FORTE"): "Ceed",
    ("Kia", "SELTOS"): "Stonic",
    ("Honda", "FIT"): "Jazz",
    ("Mitsubishi", "MIRAGE"): "Space Star",
    ("Mitsubishi", "OUTLANDER SPORT"): "ASX",
    ("Chevrolet", "SONIC"): "Aveo",
    ("Hyundai", "VENUE"): "Bayon",
    ("Toyota", "COROLLA HATCHBACK"): "Auris",
    ("Volkswagen", "GOLF SPORTWAGEN"): "Golf",
    ("Volkswagen", "GOLF ALLTRACK"): "Golf",
    # Fiat Tipo, Türkiye'de Egea adıyla satılır ve pazarın en yüksek hacimli
    # modellerinden biridir. Bu eşleme olmadan Egea sorgusu boş döner.
    ("Fiat", "TIPO"): "Egea",
    ("Lexus", "RX 350"): "RX",
    ("Lexus", "NX 300"): "NX",
    ("Lexus", "UX 250H"): "UX",
}


# ---------------------------------------------------------------------------
# Cok kelimeli model adlari
# ---------------------------------------------------------------------------
#
# NHTSA model alani "GRAND CHEROKEE LIMITED" gibi model + donanim birlikte
# gelir. Ilk kelimeyi model, kalanini donanim saymak cogu araci dogru
# ayirir AMA adi gercekten iki kelimeli olan modelleri BOZAR:
#
#   "GRAND CHEROKEE" -> model="GRAND",  motor="CHEROKEE"   (117 kayit)
#   "SANTA FE"       -> model="SANTA",  motor="FE"         (100 kayit)
#   "RANGE ROVER"    -> model="RANGE",  motor="ROVER"      ( 79 kayit)
#
# Sonuc: kullanici "Grand Cherokee" arayinca HICBIR SEY bulamaz. Urunun
# temel islevi kirilir.
#
# Cozum, ikinci kelimenin "model adinin parcasi mi yoksa donanim mi"
# oldugunu tahmin etmek degil -- tahmin, "Accord Hybrid"i de birlestirip
# bu kez tersinden bozardi. Asagida ADI GERCEKTEN COK KELIMELI olan
# modeller acikca listelenir; listede olmayan her sey eskisi gibi
# ilk-kelime kuraliyla ayrilir.
#
# Not: HYBRID / PRIME / ENERGI / LIGHTNING gibi tahrik varyantlari bilerek
# BURADA DEGIL -- onlar gercekten motor/donanim bilgisidir ve motor koduna
# ait olmalari dogrudur.
MULTIWORD_MODELS: dict[str, tuple[str, ...]] = {
    "Jeep": ("GRAND CHEROKEE", "GRAND WAGONEER"),
    "Hyundai": ("SANTA FE", "SANTA CRUZ", "GENESIS COUPE"),
    "Land Rover": ("RANGE ROVER", "DISCOVERY SPORT"),
    "Ford": ("TRANSIT CONNECT", "BRONCO SPORT", "MUSTANG MACH"),
    "Chevrolet": ("BOLT EV", "BOLT EUV", "BLAZER EV", "TRAX EV"),
    # Tesla'nin tum modelleri "MODEL X" biciminde -- ilk kelime kurali
    # hepsini tek bir "MODEL" kovasina yigiyordu.
    "Tesla": ("MODEL S", "MODEL 3", "MODEL X", "MODEL Y"),
    "Toyota": ("COROLLA CROSS", "GRAND HIGHLANDER", "FJ CRUISER", "LAND CRUISER"),
    "Volkswagen": ("ATLAS CROSS",),
    "Mitsubishi": ("OUTLANDER SPORT",),
    "BMW": ("3 SERIES", "5 SERIES", "7 SERIES", "1 SERIES", "2 SERIES",
            "4 SERIES", "6 SERIES", "8 SERIES"),
}


def split_model_and_engine(brand: str, model_text: str) -> tuple[str, str | None]:
    """
    NHTSA model alanini (model adi, motor/donanim) olarak ayirir.

    Once MULTIWORD_MODELS'e bakilir; adi gercekten iki kelimeli olan
    modeller korunur. Aksi halde ilk kelime model, kalani donanim sayilir.

    "GRAND CHEROKEE LIMITED" -> ("GRAND CHEROKEE", "LIMITED")
    "COROLLA 1.8"            -> ("COROLLA", "1.8")
    "ACCORD HYBRID"          -> ("ACCORD", "HYBRID")   # dogru: tahrik varyanti
    """
    cleaned = " ".join(model_text.strip().upper().split())
    if not cleaned:
        return "", None

    # Uzun eslesme once: "GRAND CHEROKEE" ile "GRAND WAGONEER" karismasin.
    for known in sorted(MULTIWORD_MODELS.get(brand, ()), key=len, reverse=True):
        if cleaned == known:
            return known, None
        if cleaned.startswith(known + " "):
            return known, cleaned[len(known) + 1:].strip() or None

    parts = cleaned.split()
    if len(parts) == 1:
        return parts[0], None
    return parts[0], " ".join(parts[1:])


# --------------------------------------------------------------------------
# Model adi normalizasyonu: donanim kodu != model
# --------------------------------------------------------------------------
#
# NHTSA'nin "model" alani Alman markalarinda modeli degil DONANIM KODUNU
# tasiyor. Sonuc: tek bir araba secim agacinda onlarca parcaya bolunuyordu.
#
#   BMW 3 Serisi   -> 14 ayri giris (3 Series, 320I, 328D, 330E, 340I...)
#   Mercedes C     -> 11 ayri giris (C, C200, C250, C300, C350, C400...)
#
# Kullanici "3 Serisi" secince 111 kaydin ancak birkacini goruyordu.
#
# ADLANDIRMA TURKCE: uygulama Turkce, dolayisiyla "3 Series" degil
# "3 Serisi". Ileride dil secenegi eklenirse burasi tek degisiklik noktasi.

#: BMW motosikletleri. NHTSA otomobil ve motosikleti ayni veri setinde
#: tutuyor; uygulama otomobil icin, bu kayitlar agaci kirletiyordu.
_BMW_MOTORCYCLE = re.compile(
    r"^(C6\d\d|F[678]\d\d[A-Z]*|G3\d\d|G6\d\dGS|K1\d{3}[A-Z]*|R\d{4}[A-Z]*"
    r"|S1000[A-Z]*|HP\d|[CFGKRS])$",
    re.IGNORECASE,
)

#: AMG rozetli Mercedes'lerin sayi kodlari. Bunlar ayri model sayilir --
#: E43 bir "E Serisi donanimi" degil, ayri fiyat ve ayri ariza profili olan
#: bir arac. Ayni ilke BMW'nin M modellerinde de gecerli.
_AMG_NUMBERS = ("43", "45", "53", "55", "63", "65")

#: Mercedes gövde ailesi onekleri -- uzun eslesme once denenmeli ki
#: "GLE" arayan "GL"ye takilmasin.
_MB_FAMILIES = (
    "EQS", "EQE", "EQB", "EQA", "CLA", "CLS", "GLA", "GLB", "GLC", "GLE",
    "GLK", "GLS", "SLK", "SLC", "GL", "ML", "SL", "GT",
)


def _titled(model: str) -> str:
    """
    Kurallarin hicbirine uymayan ad: yalnizca yazimi duzelt.

    "METRIS" -> "Metris", "SPRINTER" -> "Sprinter". Kanonik markalarda
    agac uretici kendi duzeltmesini uygulamadigi icin (bkz.
    is_canonicalized_brand) bu is burada bitmeli.

    Sesli harf iceren ad soylenebilir bir kelimedir ve kucultulur;
    icermeyen ad kisaltmadir ve BUYUK kalir. Duz `.capitalize()`
    "XM" -> "Xm" uretiyordu -- BMW XM gercek bir model adi.
    """
    if not model.isupper():
        return model
    if not (set(model) & set("AEIOU")):
        return model
    return model.capitalize()


def _canonical_bmw(model: str) -> str | None:
    """BMW model adi. None = kayit atilmali (motosiklet)."""
    if _BMW_MOTORCYCLE.match(model):
        return None
    # ActiveHybrid hangi seriye ait oldugu belirtilmeden geliyor; seri
    # atamak uydurma olurdu.
    if model.upper() == "ACTIVEHYBRID":
        return None

    # M modelleri AYRI: M2/M3/M5 kendi baslarina birer arac, M240i/M340i
    # ise M Performance -- ikisi de seri altina gomulmemeli. Ayri fiyat,
    # ayri suspansiyon, ayri ariza profili.
    if re.fullmatch(r"M\d{1,3}[A-Z]*", model, re.IGNORECASE):
        return model.upper().replace("I", "i") if len(model) > 2 else model.upper()

    # 320I, 328D, 750LXI -> ilk hane seriyi verir
    match = re.fullmatch(r"(\d)\d\d[A-Z]*", model, re.IGNORECASE)
    if match:
        return f"{match.group(1)} Serisi"

    # "3 Series" / "3 Serisi" -> "3 Serisi"
    match = re.fullmatch(r"(\d)\s*SER(IES|ISI)", model, re.IGNORECASE)
    if match:
        return f"{match.group(1)} Serisi"

    # i3, i4, i8, iX -- kaynakta "I3", "Ix" olarak geliyor
    match = re.fullmatch(r"I(\d)", model, re.IGNORECASE)
    if match:
        return f"i{match.group(1)}"
    if model.upper() == "IX":
        return "iX"
    return _titled(model)


def _canonical_mercedes(model: str) -> str | None:
    """Mercedes model adi. None = kayit atilmali."""
    upper = model.upper()
    # "AMG" tek basina model degil alt marka; "REDUNDANT" NHTSA'da gecen
    # gercek bir cop kayit.
    if upper in ("AMG", "REDUNDANT"):
        return None

    # AMG rozetli olanlar AYRI: E43, C63, GL63...
    match = re.fullmatch(r"([A-Z]{1,3})(\d{2})", upper)
    if match and match.group(2) in _AMG_NUMBERS:
        return upper

    # C200, E350, S560 -> "C Serisi". C204.9 gibi kasa kodlari da buraya.
    match = re.fullmatch(r"([ABCES])\d{3}(\.\d)?[A-Z]*", upper)
    if match:
        return f"{match.group(1)} Serisi"

    # Tek harf: A, B, C, E, S, G
    if re.fullmatch(r"[ABCESG]", upper):
        return f"{upper} Serisi"

    match = re.fullmatch(r"([A-Z])\s*(CLASS|SER(IES|ISI))", upper)
    if match:
        return f"{match.group(1)} Serisi"

    if re.fullmatch(r"R\d{3}", upper):
        return "R Serisi"

    # Govde ailesi: GLE350 -> GLE, CLA250 -> CLA, EQS450+ -> EQS
    for family in sorted(_MB_FAMILIES, key=len, reverse=True):
        if re.fullmatch(rf"{family}\d*\+?[A-Z]*", upper):
            return family
    return _titled(model)


#: Marka basina normalizasyon. Listede olmayan markalarda model adi
#: OLDUGU GIBI birakilir -- Toyota "Corolla", Ford "Focus" gibi adlar zaten
#: gercek model adlari.
_CANONICALIZERS = {
    "BMW": _canonical_bmw,
    "Mercedes-Benz": _canonical_mercedes,
}


#: Secim agacina GIRMEYECEK kayitlar: otomobil olmayanlar ve cop satirlar.
#
# Liste ACIK ve dar, cunku otomatik bir kural denendi ve yanlis cikti.
# "Yalnizca NHTSA'da var, Ingiltere muayenesinde yok" olcutu Hyundai Sonata,
# Accent, Audi S4, BMW iX, Lexus ES gibi Turkiye'de satilmis araclari da
# siliyordu: 3 yasindan kucuk arac muayene verisine girmiyor, bazi adlar da
# farkli yaziliyor. Bu yuzden yalnizca kesin olanlar burada; Highlander,
# Odyssey gibi "muhtemelen ABD" modelleri bilerek KALIYOR (ithal edilmis
# olabilirler ve kayitlari gercek).
NOT_PASSENGER_CARS: dict[str, frozenset[str]] = {
    # Motosikletler: NHTSA ayni veri setinde tutuyor.
    "Honda": frozenset({
        "ADV160", "CB300F", "CBR250R", "CBR300R", "CBR600RR", "CMX1100", "CRF1000",
        "CRF1000A", "CRF1000D", "CRF1100", "CRF1100A", "CRF1100D4", "CRF250L", "CTX700",
        "GL1800", "GL1800A", "GROM125", "NC700X",
    }),
    "Suzuki": frozenset({"DL1000", "DL650", "GSX-R1000", "V-STROM"}),
    # Agir ticari ve sasi: binek degil.
    "Ford": frozenset({
        "E-350", "E-450", "F-350", "F-450", "F-53", "F53", "F-550", "F-59", "F-650", "F-750",
        "POLICE", "REDUNDANT",
    }),
    "Nissan": frozenset({"NV3500", "REDUNDANT"}),
    "Toyota": frozenset({"REDUNDANT"}),
    "Volvo": frozenset({"VN", "VNL"}),
    "Chevrolet": frozenset({"CHEVEROLET"}),  # yazim hatasi, model degil
}


def is_passenger_car(brand: str, model: str) -> bool:
    return model.strip().upper() not in NOT_PASSENGER_CARS.get(brand, frozenset())


def is_canonicalized_brand(brand: str) -> bool:
    """
    Bu markanin model adlari `canonical_model` tarafindan zaten NIHAI
    bicime getiriliyor mu?

    Arac agaci uretici bunu sormak zorunda: kendi yazim duzeltmesi
    ("FOCUS" -> "Focus") kanonik adlarin uzerine yazarsa "iX" -> "Ix",
    "CLA" -> "Cla" olur. Iki ayri dogru cevap olmaz; kanonik ad kazanir.
    """
    return brand in _CANONICALIZERS


def canonical_model(brand: str, model: str) -> str | None:
    """
    Donanim kodunu model adina cevirir. None donerse kayit ATILMALI.

    Yalnizca Alman premium markalarda is yapar; digerlerinde NHTSA'nin
    model alani zaten gercek model adi tasiyor.
    """
    text = (model or "").strip()
    if not text:
        return None
    fn = _CANONICALIZERS.get(brand)
    return fn(text) if fn else text

# NHTSA'nın "components" alanındaki sabit kategori adlarının Türkçesi.
# LLM adımı çalışmadığında ya da hızlı bir önizleme istendiğinde kullanılır.
COMPONENT_TR: dict[str, str] = {
    "AIR BAGS": "Hava yastıkları",
    "BACK OVER PREVENTION": "Geri görüş / park sensörü",
    "CHILD SEAT": "Çocuk koltuğu bağlantısı",
    "COMMUNICATION": "Haberleşme / multimedya",
    "ELECTRICAL SYSTEM": "Elektrik sistemi",
    "ELECTRONIC STABILITY CONTROL": "Elektronik denge kontrolü (ESP)",
    "ENGINE": "Motor",
    "ENGINE AND ENGINE COOLING": "Motor ve motor soğutma",
    "EQUIPMENT": "Ekipman",
    "EQUIPMENT ADAPTIVE/MOBILITY": "Uyarlanabilir ekipman",
    "EXTERIOR LIGHTING": "Dış aydınlatma",
    "FORWARD COLLISION AVOIDANCE": "Öne çarpışma önleme sistemi",
    "FUEL SYSTEM, DIESEL": "Dizel yakıt sistemi",
    "FUEL SYSTEM, GASOLINE": "Benzin yakıt sistemi",
    "FUEL/PROPULSION SYSTEM": "Yakıt / tahrik sistemi",
    "HYBRID PROPULSION SYSTEM": "Hibrit tahrik sistemi",
    "LANE DEPARTURE": "Şerit takip sistemi",
    "LATCHES/LOCKS/LINKAGES": "Kilitler ve mandallar",
    "PARKING BRAKE": "El freni",
    "POWER TRAIN": "Aktarma organları (şanzıman/diferansiyel)",
    "SEAT BELTS": "Emniyet kemerleri",
    "SEATS": "Koltuklar",
    "SERVICE BRAKES": "Fren sistemi",
    "STEERING": "Direksiyon sistemi",
    "STRUCTURE": "Gövde / şasi",
    "SUSPENSION": "Süspansiyon",
    "TIRES": "Lastikler",
    "TRACTION CONTROL SYSTEM": "Çekiş kontrol sistemi",
    "TRAILER HITCHES": "Römork bağlantısı",
    "UNKNOWN OR OTHER": "Diğer / sınıflandırılmamış",
    "VEHICLE SPEED CONTROL": "Hız kontrolü / gaz sistemi",
    "VISIBILITY": "Görüş / cam sistemi",
    "VISIBILITY/WIPER": "Görüş / silecek sistemi",
    "WHEELS": "Jantlar",
    "EXTERIOR ACCESS": "Dış kapı / bagaj erişimi",
    "AIR BAGS:FRONTAL": "Hava yastıkları (ön)",
    "AIR BAGS:SIDE/WINDOW": "Hava yastıkları (yan/perde)",
}

# Bileşen kategorisine göre GENEL (araca özgü olmayan) olası neden açıklaması.
# Bu, ücretsiz/şablon tabanlı seed üretiminde (bkz. nhtsa_to_seed.py --mode
# template) kullanılır -- LLM'e hiç istek atılmadan, tamamen yerel ve
# ücretsiz çalışır. Metinler belirli bir aracın arızası hakkında UYDURULMUŞ
# bir iddia değildir; yalnızca bu bileşen kategorisinde otomotiv
# mühendisliğinde genel olarak bilinen arıza mekanizmalarını özetler.
COMPONENT_CAUSE_TR: dict[str, str] = {
    "AIR BAGS": "Hava yastığı kontrol ünitesi arızası, sensör bağlantı sorunu ya da yazılım kalibrasyon hatası kaynaklı olabilir.",
    "COMMUNICATION": "Multimedya/haberleşme ünitesinin yazılım donması ya da CAN-bus iletişim hatası kaynaklı olabilir.",
    "ELECTRICAL SYSTEM": "Kablo bağlantılarında gevşeme, kontrol ünitesi yazılım hatası, sigorta/röle arızası ya da 12V şebeke sorunları kaynaklı olabilir.",
    "ELECTRONIC STABILITY CONTROL": "ESP sensör kalibrasyonu ya da kontrol ünitesi yazılımı kaynaklı olabilir.",
    "ENGINE": "Motor kontrol ünitesi yazılımı, contalar/sızdırmazlık elemanları ya da yakıt/hava karışım sistemindeki aşınma kaynaklı olabilir.",
    "ENGINE AND ENGINE COOLING": "Soğutma sistemi sızdırmazlığı, termostat/su pompası aşınması ya da motor kontrol ünitesi yazılımı kaynaklı olabilir.",
    "EQUIPMENT": "İlgili ekipmanın montaj/bağlantı elemanlarındaki aşınma ya da üretim toleransı kaynaklı olabilir.",
    "EXTERIOR LIGHTING": "Far/lamba modülünün elektronik balastı, kablo bağlantısı ya da nem sızdırmazlığı kaynaklı olabilir.",
    "FORWARD COLLISION AVOIDANCE": "Radar/kamera sensör kalibrasyonu ya da algoritma hassasiyeti kaynaklı olabilir (yanlış pozitif algılama).",
    "FUEL SYSTEM, DIESEL": "Yakıt pompası, enjektör aşınması ya da yakıt basıncı regülasyonu kaynaklı olabilir.",
    "FUEL SYSTEM, GASOLINE": "Yakıt pompası, enjektör aşınması ya da yakıt basıncı regülasyonu kaynaklı olabilir.",
    "FUEL/PROPULSION SYSTEM": "Yakıt besleme sistemi ya da tahrik ünitesi kalibrasyonu kaynaklı olabilir.",
    "HYBRID PROPULSION SYSTEM": "Hibrit sistem kontrol yazılımı ya da güç aktarım anahtarlaması kaynaklı olabilir.",
    "LANE DEPARTURE": "Şerit takip kamerasının kalibrasyonu ya da yol çizgisi algılama algoritması kaynaklı olabilir.",
    "LATCHES/LOCKS/LINKAGES": "Kilit mekanizmasının mekanik aşınması ya da aktüatör arızası kaynaklı olabilir.",
    "PARKING BRAKE": "Elektronik el freni aktüatörü ya da kontrol ünitesi yazılımı kaynaklı olabilir.",
    "POWER TRAIN": "Şanzıman kontrol ünitesi yazılım kalibrasyonu, kavrama/konvertör aşınması ya da aktarma mili bağlantılarındaki yorulma kaynaklı olabilir.",
    "SEAT BELTS": "Emniyet kemeri geri sarma mekanizmasındaki mekanik arıza ya da ön gerdirici sensörü kaynaklı olabilir.",
    "SEATS": "Koltuk ayar mekanizmasının motor/aktüatör arızası ya da montaj bağlantısı kaynaklı olabilir.",
    "SERVICE BRAKES": "Fren diski/balata aşınması, hidrolik sistem sızdırmazlığı ya da ABS sensör hatası kaynaklı olabilir.",
    "STEERING": "Direksiyon kutusu/pompası aşınması ya da elektronik destek (EPS) kontrol ünitesi kaynaklı olabilir.",
    "STRUCTURE": "Gövde/şasi bağlantı noktalarındaki üretim toleransı ya da korozyon kaynaklı olabilir.",
    "SUSPENSION": "Amortisör/salıncak burçlarının aşınması ya da denge çubuğu bağlantı elemanları kaynaklı olabilir.",
    "TRACTION CONTROL SYSTEM": "Çekiş kontrol sensör kalibrasyonu ya da kontrol ünitesi yazılımı kaynaklı olabilir.",
    "VEHICLE SPEED CONTROL": "Gaz kelebeği kontrol ünitesi yazılımı ya da hız sabitleyici sensör hatası kaynaklı olabilir.",
    "VISIBILITY": "Ön cam/ayna sistemindeki optik bozulma ya da buğu giderme sistemi kaynaklı olabilir.",
    "VISIBILITY/WIPER": "Silecek motoru/mekanizması aşınması ya da yağmur sensörü kalibrasyonu kaynaklı olabilir.",
    "EXTERIOR ACCESS": "Kapı/bagaj kilit aktüatörü ya da mandal mekanizması kaynaklı olabilir.",
    "AIR BAGS:FRONTAL": "Ön hava yastığı sensör/kontrol ünitesi kaynaklı olabilir.",
    "AIR BAGS:SIDE/WINDOW": "Yan/perde hava yastığı sensör/kontrol ünitesi kaynaklı olabilir.",
}

GENERIC_CAUSE_TR = (
    "NHTSA verisinde bileşen kategorisi belirtilmiş ancak kesin teknik neden "
    "ayrıştırılamamıştır; yetkili serviste fiziksel kontrol önerilir."
)


def cause_for_component(component: str) -> str:
    """Bileşen için genel (araca özgü olmayan) olası neden açıklamasını döndürür."""
    return COMPONENT_CAUSE_TR.get(component.strip().upper(), GENERIC_CAUSE_TR)


# Bu bileşenler ya araca özgü kronik arıza sayılmaz (lastik, çocuk koltuğu)
# ya da anlamlı bir teşhis üretmez (bilinmeyen). Gruplama sırasında elenir.
SKIP_COMPONENTS: set[str] = {
    "CHILD SEAT",
    "TIRES",
    "TRAILER HITCHES",
    "EQUIPMENT ADAPTIVE/MOBILITY",
    "UNKNOWN OR OTHER",
}


def normalize_model(brand: str, us_model: str) -> str:
    """
    ABD model adını Türkiye'deki karşılığına çevirir; eşleşme yoksa AYNEN döner.

    Model adları .title() ile normalize EDİLMEZ: araç modelleri büyük harf
    kısaltmalar içerir ve title() bunları bozar -- "XC40" -> "Xc40",
    "CR-V" -> "Cr-V", "C-HR" -> "C-Hr". Kaynak neyse o korunur.
    """
    return MODEL_ALIASES.get((brand, us_model.strip().upper()), us_model.strip())


def translate_component(component: str) -> str:
    """NHTSA bileşen adını Türkçeye çevirir; sözlükte yoksa orijinalini döner."""
    return COMPONENT_TR.get(component.strip().upper(), component.strip().title())
