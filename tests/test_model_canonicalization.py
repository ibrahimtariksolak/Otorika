"""
Donanim kodu != model.

NHTSA'nin "model" alani Alman markalarinda modeli degil DONANIM KODUNU
tasiyor. Duzeltilmeden once secim agacinda:

    BMW 3 Serisi   -> 14 ayri giris (3 Series, 320I, 328D, 330E, 340I...)
    Mercedes C     -> 11 ayri giris (C, C200, C250, C300, C350, C400...)

Kullanici "3 Serisi" secince 111 kaydin ancak birkacini goruyordu.

Ayrica NHTSA otomobil ve motosikleti ayni veri setinde tutuyor; BMW'nin
R1250, K1600B, F800 gibi motosikletleri arac agacina sizmisti.
"""
import pytest

from seed.nhtsa_config import canonical_model, is_canonicalized_brand


# --------------------------------------------------------------------------
# BMW
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "raw,expected",
    [
        # Donanim kodunun ILK HANESI seriyi verir.
        ("320I", "3 Serisi"),
        ("328D", "3 Serisi"),
        ("328XD", "3 Serisi"),
        ("330E", "3 Serisi"),
        ("340I", "3 Serisi"),
        ("128I", "1 Serisi"),
        ("550I", "5 Serisi"),
        ("750LXI", "7 Serisi"),
        ("850I", "8 Serisi"),
        # Ingilizce ad da ayni yere gider -- uygulama Turkce.
        ("3 SERIES", "3 Serisi"),
        ("1 SERIES", "1 Serisi"),
    ],
)
def test_bmw_trim_codes_collapse_to_series(raw, expected):
    assert canonical_model("BMW", raw) == expected


@pytest.mark.parametrize("raw", ["M2", "M3", "M4", "M5", "M6"])
def test_bmw_m_models_stay_separate(raw):
    """
    M2/M3/M5 kendi baslarina birer arac -- ayri fiyat, ayri suspansiyon,
    ayri ariza profili. Seri altina gomulmemeliler.
    """
    assert canonical_model("BMW", raw) == raw


@pytest.mark.parametrize(
    "raw,expected",
    [("M235I", "M235i"), ("M240I", "M240i"), ("M340I", "M340i"), ("M550I", "M550i")],
)
def test_bmw_m_performance_also_stays_separate(raw, expected):
    """
    M240i de ayri kalir. M Performance modelleri seri donanimi degil;
    kullanici bunlari ayri arac olarak ariyor.
    """
    assert canonical_model("BMW", raw) == expected


@pytest.mark.parametrize(
    "raw,expected",
    [("I3", "i3"), ("I4", "i4"), ("I8", "i8"), ("IX", "iX")],
)
def test_bmw_electric_names_are_cased_correctly(raw, expected):
    """BMW'nin elektrikli serisi kucuk 'i' ile yazilir: i3, i8, iX."""
    assert canonical_model("BMW", raw) == expected


@pytest.mark.parametrize("raw", ["X1", "X3", "X5", "X7", "XM", "Z4"])
def test_bmw_suv_names_are_untouched(raw):
    """
    X ve Z modelleri gercek model adlari.

    "XM" ozellikle onemli: duz `.capitalize()` bunu "Xm" yapiyordu.
    """
    assert canonical_model("BMW", raw) == raw


@pytest.mark.parametrize(
    "raw",
    ["R1250", "R1200", "K1600B", "F800", "F700", "C600", "C650", "G650GS",
     "G", "K", "R", "S"],
)
def test_bmw_motorcycles_are_dropped(raw):
    """
    Uygulama OTOMOBIL icin. Motosiklet kayitlari secim agacini kirletiyor
    ve kullaniciya asla ise yaramayacak 12 giris gosteriyordu.
    """
    assert canonical_model("BMW", raw) is None


# --------------------------------------------------------------------------
# Mercedes-Benz
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("C200", "C Serisi"),
        ("C300", "C Serisi"),
        ("C350E", "C Serisi"),
        # Kasa kodu da ayni araca isaret eder.
        ("C204", "C Serisi"),
        ("C204.9", "C Serisi"),
        ("E350", "E Serisi"),
        ("S560", "S Serisi"),
        ("R350", "R Serisi"),
        # Tek harf de seri demek.
        ("C", "C Serisi"),
        ("E", "E Serisi"),
        ("G", "G Serisi"),
    ],
)
def test_mercedes_trim_codes_collapse_to_class(raw, expected):
    assert canonical_model("Mercedes-Benz", raw) == expected


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("GLE350", "GLE"),
        ("GLE300D", "GLE"),
        ("CLA250", "CLA"),
        ("GLK250", "GLK"),
        ("ML350", "ML"),
        ("SLK250", "SLK"),
        ("EQS450", "EQS"),
        ("EQS450+", "EQS"),
        ("GL450", "GL"),
    ],
)
def test_mercedes_body_families_collapse_to_prefix(raw, expected):
    """
    GLE350 ile GLE450 ayni gövde. Uzun eslesme once denenmeli ki "GLE"
    arayan "GL"ye takilmasin.
    """
    assert canonical_model("Mercedes-Benz", raw) == expected


@pytest.mark.parametrize("raw", ["E43", "GL63", "C63", "A45", "E53"])
def test_mercedes_amg_models_stay_separate(raw):
    """
    AMG rozetli araclar ayri model. E43 bir "E Serisi donanimi" degil --
    ayri fiyat, ayri ariza profili. BMW'nin M'leriyle ayni ilke.
    """
    assert canonical_model("Mercedes-Benz", raw) == raw


@pytest.mark.parametrize("raw", ["AMG", "REDUNDANT"])
def test_mercedes_junk_entries_are_dropped(raw):
    """
    "AMG" model degil alt marka. "REDUNDANT" ise NHTSA'da gecen gercek bir
    cop kayit -- veriyi olduğu gibi almanin bedeli.
    """
    assert canonical_model("Mercedes-Benz", raw) is None


@pytest.mark.parametrize("raw,expected", [("METRIS", "Metris"), ("SPRINTER", "Sprinter")])
def test_commercial_vehicles_are_kept(raw, expected):
    """Ticari araclar kapsamda; yalnizca yazimlari duzelir."""
    assert canonical_model("Mercedes-Benz", raw) == expected


# --------------------------------------------------------------------------
# Diger markalara DOKUNULMAZ
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "brand,raw",
    [
        ("Toyota", "COROLLA"),
        ("Ford", "FOCUS"),
        ("Renault", "CLIO"),
        # Bu adlar Alman kurallarina benziyor ama baska markalarda
        # gercek model adlari -- bozulmamalilar.
        ("Audi", "A3"),
        ("Audi", "Q5"),
        ("Mazda", "3"),
    ],
)
def test_other_brands_are_untouched(brand, raw):
    """
    Kural YALNIZCA BMW ve Mercedes'te calisir. Audi A3'u "A Serisi" yapmak
    ya da Mazda 3'u bolmek veriyi bozardi.
    """
    assert canonical_model(brand, raw) == raw
    assert not is_canonicalized_brand(brand)


def test_canonicalized_brands_are_declared():
    """
    Arac agaci ureticinin bunu sormasi gerekiyor: kendi yazim duzeltmesini
    kanonik adlarin uzerine yazarsa "iX" -> "Ix", "CLA" -> "Cla" olur.
    """
    assert is_canonicalized_brand("BMW")
    assert is_canonicalized_brand("Mercedes-Benz")


def test_empty_model_is_dropped():
    assert canonical_model("BMW", "") is None
    assert canonical_model("BMW", "   ") is None
