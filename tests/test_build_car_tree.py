"""
Kademeli araç seçim ağacının üretimi.

NEDEN BU TESTLER VAR

Ağaç eskiden YALNIZCA editoryal seed'den (285 kayıt) üretiliyordu. Sonuç:
veritabanında Türkiye pazarı markalarında 548 model varken seçim listesinde
121 model görünüyordu. Kullanıcı arabasını listede bulamadığı için satın alma
öncesi rapor "çalışmıyor" gibi görünüyordu -- oysa kayıtlar oradaydı,
seçemiyordu.

Ağacı editoryal veriyle kurmanın bir gerekçesi vardı: motor adları. NHTSA'nın
motor alanı ABD donanım adı taşıyor ("SD", "SPORT", "1500", "HYBRID"). Ama bu
gerekçe yalnızca MOTOR seviyesi için geçerliydi; model ve yıl seviyesini de
kısıtlamak gereksiz bir bedeldi.

Bu yüzden seviyeler artık farklı kaynaklardan gelir ve testler bu ayrımı
koruyor.
"""
import json

import pytest

from seed import build_car_tree_v2 as builder


def _record(brand, model, engine=None, year_from=2015, year_to=2020, **extra):
    rec = {
        "brand": brand,
        "model": model,
        "engine_code": engine,
        "year_from": year_from,
        "year_to": year_to,
        "title": "Test arızası",
        "symptom": "Belirti",
        "probable_cause": "Neden",
        "source_type": extra.get("source_type", "nhtsa"),
        "confidence": "medium",
    }
    return rec


@pytest.fixture()
def seed_dir(tmp_path, monkeypatch):
    """Builder'ı geçici bir seed klasörüne bağlar."""
    monkeypatch.setattr(builder, "SEED_DIR", tmp_path)
    monkeypatch.setattr(builder, "EDITORIAL_FILE", tmp_path / "chronic_issues_seed.json")

    def write(editorial=(), nhtsa=()):
        (tmp_path / "chronic_issues_seed.json").write_text(
            json.dumps(list(editorial), ensure_ascii=False), encoding="utf-8"
        )
        (tmp_path / "chronic_issues_nhtsa.json").write_text(
            json.dumps(list(nhtsa), ensure_ascii=False), encoding="utf-8"
        )

    return write


# --------------------------------------------------------------------------
# Yazım tekilleştirme
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("FOCUS", "Focus"),
        ("GRAND CHEROKEE", "Grand Cherokee"),
        ("SANTA FE", "Santa Fe"),
        # Rakam içeren parçalar OLDUĞU GİBİ kalır.
        ("RAV4", "RAV4"),
        ("F-150", "F-150"),
        ("ID.4", "ID.4"),
        # Sesli harf içermeyen parça KISALTMADIR, büyük kalır.
        ("CR-V", "CR-V"),
        ("C-HR", "C-HR"),
        ("BMW", "BMW"),
        ("MG", "MG"),
        ("DS", "DS"),
        # Karışık: kısaltma büyük, söylenebilir kelime düzgün yazım.
        ("X-TRAIL", "X-Trail"),
        ("MODEL Y", "Model Y"),
        # Sesli harf VARSA kısaltma değildir -- uzunluğa bakan bir kural
        # burada "Santa FE" üretiyordu.
        ("SANTA FE", "Santa Fe"),
        ("KIA", "Kia"),
        ("SEAT", "Seat"),
    ],
)
def test_pretty_does_not_break_known_names(raw, expected):
    """
    Düz `.title()` kullanamayız: "RAV4" -> "Rav4", "CR-V" -> "Cr-V" olurdu.

    Model adı kullanıcının aracını tanıdığı metindir; bozmak, listede
    aradığını bulamaması demek.
    """
    assert builder._pretty(raw) == expected


def test_editorial_spelling_wins(seed_dir):
    """
    Aynı araç iki yazımla geliyorsa EDİTORYAL yazım kazanır.

    Gerçekte 31 model iki metin olarak duruyordu: NHTSA "FOCUS", editoryal
    "Focus". Arama `ilike` olduğu için çalışıyordu ama ağaç bunları iki ayrı
    model sanıyordu.
    """
    seed_dir(
        editorial=[_record("Ford", "Focus", "1.5 TDCi", source_type="editorial")],
        nhtsa=[_record("FORD", "FOCUS")],
    )
    tree = builder.build_tree()
    assert list(tree) == ["Ford"]
    assert list(tree["Ford"]) == ["Focus"], "aynı model iki kez girmemeli"


def test_uppercase_is_normalised_without_editorial(seed_dir):
    """Editoryal karşılığı olmayan model de düzgün yazımla girmeli."""
    seed_dir(editorial=[], nhtsa=[_record("HYUNDAI", "ELANTRA")])
    tree = builder.build_tree()
    assert tree == {"Hyundai": {"Elantra": {"years": [2015, 2020], "engines": {}}}}


# --------------------------------------------------------------------------
# Seviyeler farklı kaynaklardan
# --------------------------------------------------------------------------


def test_models_come_from_every_source(seed_dir):
    """
    ASIL DÜZELTME: model listesi tüm kaynaklardan gelmeli.

    Yalnızca editoryal okunduğunda 548 modelin 121'i görünüyordu.
    """
    seed_dir(
        editorial=[_record("Ford", "Focus", "1.5 TDCi", source_type="editorial")],
        nhtsa=[_record("Ford", "Mondeo"), _record("Ford", "Kuga")],
    )
    tree = builder.build_tree()
    assert set(tree["Ford"]) == {"Focus", "Mondeo", "Kuga"}


def test_engines_come_only_from_editorial(seed_dir):
    """
    NHTSA'nın motor alanı ABD donanım adı taşır ("SD", "SPORT", "1500").

    Bunları Türkiye'deki kullanıcıya motor seçeneği diye sunmak anlamsız
    olurdu; motor listesi editoryal kalır.
    """
    seed_dir(
        editorial=[_record("Ford", "Focus", "1.5 TDCi", source_type="editorial")],
        nhtsa=[_record("Ford", "Focus", "SPORT"), _record("Ford", "Kuga", "HYBRID")],
    )
    tree = builder.build_tree()
    assert list(tree["Ford"]["Focus"]["engines"]) == ["1.5 TDCi"]
    assert tree["Ford"]["Kuga"]["engines"] == {}, (
        "NHTSA donanım adı motor listesine sızmamalı"
    )


def test_model_without_engine_still_has_years(seed_dir):
    """
    Motoru olmayan model yıl aralığını KAYBETMEMELİ.

    Yılı motora bağlı bıraksaydık modellerin çoğunda (551'de 430) yıl
    seçimi hiç açılmazdı -- kullanıcı aracını bulup yine ilerleyemezdi.
    """
    seed_dir(editorial=[], nhtsa=[_record("Ford", "Mondeo", None, 2012, 2020)])
    entry = builder.build_tree()["Ford"]["Mondeo"]
    assert entry["engines"] == {}
    assert entry["years"] == [2012, 2020]


def test_year_ranges_are_unions(seed_dir):
    """
    Aynı model farklı nesillerde geçebilir; aralık BİRLEŞİMDİR.

    Kesişim alsaydık iki kaydın farklı nesilleri anlatması durumunda
    geçerli yılları eleyebilirdik.
    """
    seed_dir(
        editorial=[],
        nhtsa=[
            _record("Renault", "Clio", None, 2005, 2012),
            _record("Renault", "Clio", None, 2019, 2024),
        ],
    )
    assert builder.build_tree()["Renault"]["Clio"]["years"] == [2005, 2024]


def test_records_without_years_are_skipped(seed_dir):
    """
    Yıl aralığı olmayan kayıt ağaca giremez.

    Arayüz "2013-?" gibi anlamsız bir aralık gösterirdi.
    """
    seed_dir(editorial=[], nhtsa=[_record("Ford", "Kuga", None, None, None)])
    assert builder.build_tree() == {}


def test_skipped_records_are_ignored(seed_dir):
    """nhtsa_to_seed'in `_skipped` işaretlediği gruplar ağaca girmemeli."""
    seed_dir(
        editorial=[],
        nhtsa=[{"_skipped": True, "_source_key": "x"}, _record("Ford", "Kuga")],
    )
    assert list(builder.build_tree()["Ford"]) == ["Kuga"]


# --------------------------------------------------------------------------
# Üretilen kod
# --------------------------------------------------------------------------


def test_output_is_deterministic(seed_dir):
    """
    Sıra deterministik olmalı ki dosya farkı yalnızca gerçek veri
    değiştiğinde oluşsun.
    """
    seed_dir(
        editorial=[],
        nhtsa=[_record("Ford", "Mondeo"), _record("Ford", "Kuga"), _record("Audi", "A3")],
    )
    tree = builder.build_tree()
    assert list(tree) == ["Audi", "Ford"]
    assert list(tree["Ford"]) == ["Kuga", "Mondeo"]


def test_dart_output_uses_single_quotes(seed_dir):
    """
    Üretilen Dart dosyası `prefer_single_quotes` lint kuralını ihlal etmemeli.

    json.dumps çift tırnak kullanır; bu eskiden 400'den fazla uyarı
    üretiyordu. Dosya elle düzenlenmediği için uyarıyı bastırmak yerine
    doğru biçimde üretmek daha temiz.
    """
    seed_dir(editorial=[], nhtsa=[_record("Ford", "Kuga")])
    dart = builder.emit_dart(builder.build_tree())
    assert "'Ford'" in dart
    assert '"Ford"' not in dart


def test_dart_and_typescript_expose_same_models(seed_dir):
    """İki arayüz aynı ağacı görmeli; ayrışırlarsa web ve mobil farklılaşır."""
    seed_dir(
        editorial=[_record("Ford", "Focus", "1.5 TDCi", source_type="editorial")],
        nhtsa=[_record("Ford", "Mondeo")],
    )
    tree = builder.build_tree()
    dart = builder.emit_dart(tree)
    ts = builder.emit_typescript(tree)
    for model in ("Focus", "Mondeo"):
        assert f"'{model}'" in dart
        assert f'"{model}"' in ts


def test_non_cars_stay_out_of_the_tree_but_us_market_cars_stay_in(seed_dir):
    """
    Motosiklet ve agir ticari arac seciciye girmemeli. Ama "ABD'de satiliyor"
    tek basina eleme sebebi DEGIL: otomatik bir eleme Sonata, Accent gibi
    Turkiye'de satilmis araclari da siliyordu.
    """
    seed_dir(
        nhtsa=[
            _record("Honda", "GL1800"),
            _record("Ford", "F-650"),
            _record("Hyundai", "Sonata"),
            _record("Toyota", "Highlander"),
        ]
    )
    tree = builder.build_tree()
    assert "GL1800" not in tree.get("Honda", {})
    assert "F-650" not in tree.get("Ford", {})
    assert "Sonata" in tree["Hyundai"]
    assert "Highlander" in tree["Toyota"]
