"""
NHTSA verisini OtoIQ'nun Türkiye pazarı sözlüğüne çeviren eşleme tabloları.

Neden gerekli: NHTSA (ABD Karayolu Trafik Güvenliği İdaresi) verisi ABD
pazarına aittir. Aynı araç Türkiye'de çoğu zaman farklı bir isimle satılır
(Ford Escape = Kuga, Nissan Rogue = X-Trail gibi) ve bazı markalar ABD'de
hiç satılmaz (Dacia, Opel, Peugeot, Citroen, Skoda, Seat, Tofaş...).

Bu dosya üç şeyi tanımlar:
1. BRAND_MAP      : NHTSA'nın büyük harfli marka adı -> OtoIQ marka adı
2. MODEL_ALIASES  : (marka, ABD model adı) -> Türkiye model adı
3. COMPONENT_TR   : NHTSA bileşen kodu -> Türkçe karşılık (LLM'siz fallback)

BRAND_MAP'te olmayan markalar ingest sırasında tamamen atlanır -- yani
"Türkiye'de satılmayan Buick/GMC/Ram" gibi kayıtlar veritabanına hiç girmez.
"""
from seed.tr_market import nhtsa_brand_map

# NHTSA'daki marka adı (upper-case) -> OtoIQ'daki marka adı.
#
# Liste artık burada elle tutulmuyor: Türkiye pazarı marka kaydı tek yerde
# (seed/tr_market.py) ve hangi markanın hangi kaynaktan doldurulabileceği
# orada gerekçesiyle duruyor. Burada yalnızca NHTSA'da karşılığı olanlar
# süzülür -- Renault/Peugeot/Opel gibi ABD'de satılmayanlar otomatik düşer.
BRAND_MAP: dict[str, str] = nhtsa_brand_map()

# ABD'de farklı isimle satılan modeller. Anahtar: (OtoIQ marka, ABD model adı)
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
