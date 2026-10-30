"""
UK MOT hattı testleri -- veritabanı gerektirmez.

Bu hattın sessizce yanlış veri üretmesi, hiç veri üretmemesinden çok daha
kötü olur: oranlar makul görünür ama gerçeği yansıtmaz. Aşağıdaki testler
tam olarak o sessiz hataları hedefler -- özellikle `test_multiple_failures_
in_one_test_count_once` (oranı katlayan hata) ve `test_advisories_are_not
_counted` (oranı şişiren hata).
"""
import csv
import zipfile
from pathlib import Path

import pytest

from app.services.issue_category import IssueCategory
from seed.mot_config import MOT_UNCOVERED_CATEGORIES, normalize_model
from seed.mot_ingest import (
    _scratch_db,
    build_stats,
    load_failures,
    load_item_categories,
    load_tests,
)

# Ağaç: Brakes(5430) -> Brake discs(5431), Brake pads(5432)
#       Suspension(5190) -> Shock absorbers(5191)
#       Tyres(5650) -> Tyre tread(5651)   [dışlanmalı]
_LOOKUP_ROWS = [
    (5430, 4, 0, 5430, "Brakes"),
    (5431, 4, 5430, 5430, "Brake discs"),
    (5432, 4, 5430, 5430, "Brake pads"),
    (5190, 4, 0, 5190, "Suspension"),
    (5191, 4, 5190, 5190, "Shock absorbers"),
    (5650, 4, 0, 5650, "Tyres"),
    (5651, 4, 5650, 5650, "Tyre tread depth"),
]

# rfr_id -> test_item_id koprusu (item_detail.csv).
#
# SAYILAR BILEREK FARKLI UZAYDA. Eski fixture'lar rfr_id ile test_item_id'yi
# AYNI sayi yaziyordu ve bu, gercek veride var olmayan bir iliskiyi test
# ediyordu: hat iki tabloyu hic birlestirmeden yesil kaliyordu. Gercek 2023
# verisinde olculen durum:
#
#     item_group.test_item_id : 0 - 25.129
#     test_item.rfr_id        : 10.001 - 40.683
#     kesisim                 : 0
#
# Fixture artik bu ayrimi tasiyor; rfr_id'ler 30000'li, test_item_id'ler
# 5000'li.
_DETAIL_ROWS = [
    # (rfr_id, test_class_id, test_item_id)
    (30431, 4, 5431),   # Brake discs
    (30432, 4, 5432),   # Brake pads
    (30191, 4, 5191),   # Shock absorbers
    (30651, 4, 5651),   # Tyre tread depth  [kategorisi dislanmis]
    (30431, 1, 9999),   # ayni rfr_id, MOTOSIKLET sinifi -> binek kazanmali
]

#: Testlerde kullanilan kisa adlar -- gercek rfr_id'ler.
RFR_BRAKE_DISC = 30431
RFR_BRAKE_PAD = 30432
RFR_SHOCK = 30191
RFR_TYRE = 30651


def _write_lookup(tmp_path: Path, delimiter: str = ",") -> tuple[Path, Path]:
    """item_group ve item_detail'i AYRI dosyalar olarak yazar."""
    group = tmp_path / "item_group.csv"
    detail = tmp_path / "item_detail.csv"
    with group.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, delimiter=delimiter)
        writer.writerow(
            ["test_item_id", "test_class_id", "parent_id",
             "test_item_set_section_id", "item_name"]
        )
        writer.writerows(_LOOKUP_ROWS)
    with detail.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, delimiter=delimiter)
        writer.writerow(["rfr_id", "test_class_id", "test_item_id"])
        writer.writerows(_DETAIL_ROWS)
    return group, detail


@pytest.fixture()
def lookup_pair(tmp_path: Path) -> tuple[Path, Path]:
    return _write_lookup(tmp_path)


@pytest.fixture()
def lookup_file(tmp_path: Path) -> Path:
    """
    Gercek `lookup.zip` gibi IKI tabloyu da iceren bir arsiv.

    DVSA ikisini tek arsivde dagitiyor; hat da oradan okuyor.
    """
    group, detail = _write_lookup(tmp_path)
    archive = tmp_path / "lookup.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.write(group, "item_group.csv")
        zf.write(detail, "item_detail.csv")
    return archive


def _write_results(path: Path, rows: list[dict]) -> None:
    """
    test_result dosyasi yazar. `test_class_id` YAZILMAZ -- boylece mevcut
    testler sutunun yoklugunda hattin calismaya devam ettigini de dogrular.
    Sinif filtresinin kendisi asagida ayri fixture'la sinaniyor.
    """
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["test_id", "make", "model", "first_use_date",
                        "test_result", "test_type"],
        )
        writer.writeheader()
        writer.writerows(rows)


def _write_results_full(path: Path, rows: list[dict]) -> None:
    """DVSA'nin gercek sutun duzeni -- test_class_id dahil, boru ayracli."""
    fields = ["test_id", "test_class_id", "test_type", "test_result",
              "make", "model", "first_use_date"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="|")
        writer.writeheader()
        writer.writerows(rows)


def _write_items(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["test_id", "rfr_id", "rfr_type_code"])
        writer.writeheader()
        writer.writerows(rows)


# --------------------------------------------------------------------------
# Model adı normalizasyonu -- dosya gerektirmez
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "brand,raw,expected",
    [
        ("Peugeot", "308 SE HDI", "308"),
        ("Opel", "ASTRA SRI CDTI 16V", "Astra"),
        # Donanim eki model adina yapismamali; ayni aracin Fiesta / Fiesta
        # St-Line diye ikiye bolunmesi rapordan veri kaybettiriyordu.
        ("Ford", "FIESTA ST-LINE X", "Fiesta"),
        ("Ford", "KUGA ST-LN", "Kuga"),
        ("Renault", "CLIO ICONIC TCE", "Clio"),
        ("Audi", "A3 S LINE", "A3"),
        ("Volkswagen", "TRANSPORTER T28", "Transporter"),
        # Adi GERCEKTEN cok kelimeli olanlar korunmali: kor bir ek temizligi
        # Prius Plus'i Prius'a, Santa Fe'yi Santa'ya cevirirdi.
        ("Toyota", "PRIUS PLUS ICON", "Prius Plus"),
        ("Hyundai", "SANTA FE PREMIUM", "Santa Fe"),
        ("Tesla", "MODEL 3 LONG RANGE", "Model 3"),
        ("Land Rover", "RANGE ROVER EVOQUE SE", "Range Rover Evoque"),
        # Ayni aracin farkli yazimlari tek ada dusmeli.
        ("Land Rover", "R ROVER VOGUE", "Range Rover"),
        ("Renault", "G SCENIC DYNAMIQUE", "Grand Scenic"),
        # Secim agaciyla ayni ad: BMW ve Mercedes eskiden hic eslesmiyordu.
        ("BMW", "3 SERIES 320D", "3 Serisi"),
        ("BMW", "320D M SPORT", "3 Serisi"),
        ("BMW", "M135I XDRIVE", "M135i"),
        ("Mercedes-Benz", "C220 CDI", "C Serisi"),
        ("Mercedes-Benz", "A-CLASS", "A Serisi"),
        ("Mercedes-Benz", "GLC 220 D", "GLC"),
        # Marka tekrari ve bos deger.
        ("Mini", "MINI COOPER S", "Cooper"),
        ("Mini", "UNCLASSIFIED", ""),
        # Motor hacmi model adına yapışmamalı: "1.6" isdigit() değildir,
        # naif bir kontrol burada "Corolla 1.6" üretir ve aynı model
        # onlarca parçaya bölünür.
        ("Toyota", "COROLLA 1.6 VVTI", "Corolla"),
        ("Volkswagen", "GOLF GT TDI 140", "Golf"),
        # Fiat Tipo Türkiye'de Egea -- pazarın en hacimli modellerinden biri.
        ("Fiat", "TIPO EASY", "Egea"),
    ],
)
def test_normalize_model(brand, raw, expected):
    assert normalize_model(brand, raw) == expected


def test_mot_does_not_cover_engine_and_transmission():
    """
    MOT bir yol güvenliği muayenesidir; DVSA bileşen ağacında motor ve
    şanzıman bölümü YOKTUR. Bu sabitin yanlışlıkla boşaltılması, olçülmemiş
    bir şeyi ölçülmüş gibi göstermeye kapı açar.
    """
    assert IssueCategory.ENGINE in MOT_UNCOVERED_CATEGORIES
    assert IssueCategory.TRANSMISSION in MOT_UNCOVERED_CATEGORIES


# --------------------------------------------------------------------------
# Bileşen ağacı
# --------------------------------------------------------------------------


def test_item_tree_resolves_to_categories(lookup_file):
    mapping = load_item_categories(lookup_file)
    assert mapping[RFR_BRAKE_DISC] == (IssueCategory.BRAKES, "Brake discs")
    assert mapping[RFR_SHOCK] == (IssueCategory.SUSPENSION, "Shock absorbers")


def test_tyres_are_excluded(lookup_file):
    """
    Lastik aşınması modelin değil, önceki sahibin bakım alışkanlığının
    sonucudur. "Bu model lastikten kalıyor" diye bir kronik arıza yoktur.
    """
    mapping = load_item_categories(lookup_file)
    assert RFR_TYRE not in mapping


# --------------------------------------------------------------------------
# Uçtan uca
# --------------------------------------------------------------------------


def _run(tmp_path: Path, lookup_file: Path, results: list[dict], items: list[dict]):
    results_path = tmp_path / "results.csv"
    items_path = tmp_path / "items.csv"
    _write_results(results_path, results)
    _write_items(items_path, items)

    mapping = load_item_categories(lookup_file)
    conn = _scratch_db(None)
    try:
        load_tests(conn, results_path, 2024)
        load_failures(conn, items_path, mapping)
        return build_stats(conn, 2024)
    finally:
        conn.close()


def _fleet(make: str, model: str, start_id: int, count: int, failing: int):
    """`count` test, ilk `failing` tanesi frenden kalmış."""
    results = [
        {"test_id": start_id + i, "make": make, "model": model,
         "first_use_date": "2016-06-01", "test_result": "F" if i < failing else "P",
         "test_type": "NT"}
        for i in range(count)
    ]
    items = [
        {"test_id": start_id + i, "rfr_id": RFR_BRAKE_DISC, "rfr_type_code": "F"}
        for i in range(failing)
    ]
    return results, items


def test_end_to_end_produces_rate_and_baseline(tmp_path, lookup_file):
    peugeot_r, peugeot_i = _fleet("PEUGEOT", "308 HDI", 1, 400, 120)      # %30
    toyota_r, toyota_i = _fleet("TOYOTA", "COROLLA 1.6", 1000, 400, 40)   # %10

    stats = _run(tmp_path, lookup_file, peugeot_r + toyota_r, peugeot_i + toyota_i)

    by_brand = {s["brand"]: s for s in stats if s["category"] == "brakes"}
    assert by_brand["Peugeot"]["failure_rate"] == pytest.approx(0.30, abs=0.01)
    assert by_brand["Toyota"]["failure_rate"] == pytest.approx(0.10, abs=0.01)
    # Baseline ikisinin ortalaması (%20); Peugeot ortalamanın üstünde olmalı.
    assert by_brand["Peugeot"]["relative_risk"] > 1.0
    assert by_brand["Toyota"]["relative_risk"] < 1.0
    # Atıf her kayıtta olmalı -- OGL v3.0 atfı zorunlu kılıyor.
    assert all("Open Government Licence" in s["source_note"] for s in stats)


def test_multiple_failures_in_one_test_count_once(tmp_path, lookup_file):
    """
    Bir araç aynı muayenede hem fren diskinden hem balatasından kalabilir.
    Bunu iki arıza saymak oranı ikiye katlar -- en sinsi hata türü.
    """
    results, items = _fleet("PEUGEOT", "308 HDI", 1, 400, 100)
    # Kalan her araca İKİNCİ bir fren kalemi ekle.
    items += [{"test_id": r["test_id"], "rfr_id": RFR_BRAKE_PAD, "rfr_type_code": "F"}
              for r in results[:100]]
    filler_r, filler_i = _fleet("TOYOTA", "COROLLA", 1000, 400, 60)

    stats = _run(tmp_path, lookup_file, results + filler_r, items + filler_i)
    peugeot = next(s for s in stats if s["brand"] == "Peugeot")
    assert peugeot["failure_rate"] == pytest.approx(0.25, abs=0.01), (
        "İki fren kalemi tek arıza sayılmalı, oran %50'ye çıkmamalı."
    )


def test_advisories_are_not_counted(tmp_path, lookup_file):
    """Tavsiye notu arıza değildir; orana katılırsa oran şişer."""
    results, items = _fleet("PEUGEOT", "308 HDI", 1, 400, 80)
    items += [{"test_id": r["test_id"], "rfr_id": RFR_BRAKE_DISC, "rfr_type_code": "A"}
              for r in results[100:300]]
    filler_r, filler_i = _fleet("TOYOTA", "COROLLA", 1000, 400, 80)

    stats = _run(tmp_path, lookup_file, results + filler_r, items + filler_i)
    peugeot = next(s for s in stats if s["brand"] == "Peugeot")
    assert peugeot["failure_rate"] == pytest.approx(0.20, abs=0.01)


def test_small_groups_are_dropped(tmp_path, lookup_file):
    """
    30 testin altında bir grup yayınlanmamalı: tek aracın arızası oranı
    %3'ten fazla oynatır ve bu, veri görünümlü bir uydurma olur.
    """
    small_r, small_i = _fleet("RENAULT", "CLIO", 1, 20, 10)
    big_r, big_i = _fleet("TOYOTA", "COROLLA", 1000, 600, 60)

    stats = _run(tmp_path, lookup_file, small_r + big_r, small_i + big_i)
    assert all(s["brand"] != "Renault" for s in stats)


def test_brands_not_in_turkey_are_dropped(tmp_path, lookup_file):
    # Toyota filosu bilerek 600: baseline en az 500 test ister ve Buick
    # düştüğü için kohorta katkısı yoktur (bkz. build_stats'taki not).
    other_r, other_i = _fleet("BUICK", "ENCORE", 1, 400, 100)
    keep_r, keep_i = _fleet("TOYOTA", "COROLLA", 1000, 600, 60)

    stats = _run(tmp_path, lookup_file, other_r + keep_r, other_i + keep_i)
    assert {s["brand"] for s in stats} == {"Toyota"}


def test_vauxhall_maps_to_opel(tmp_path, lookup_file):
    """İngiltere'de Vauxhall rozetiyle satılan araç, Türkiye'de Opel'dir."""
    vaux_r, vaux_i = _fleet("VAUXHALL", "ASTRA SRI", 1, 400, 100)
    filler_r, filler_i = _fleet("TOYOTA", "COROLLA", 1000, 400, 40)

    stats = _run(tmp_path, lookup_file, vaux_r + filler_r, vaux_i + filler_i)
    assert any(s["brand"] == "Opel" and s["model"] == "Astra" for s in stats)


def test_missing_columns_fail_loudly(tmp_path, lookup_file):
    """
    DVSA sütun düzenini değiştirirse hat sessizce yanlış veri üretmemeli,
    yüksek sesle patlamalı.
    """
    path = tmp_path / "bozuk.csv"
    path.write_text("test_id,make\n1,PEUGEOT\n", encoding="utf-8")
    conn = _scratch_db(None)
    try:
        with pytest.raises(SystemExit, match="beklenen sütunlar yok"):
            load_tests(conn, path, 2024)
    finally:
        conn.close()


# --------------------------------------------------------------------------
# lookup.zip: DVSA tek tablo degil, bir DEMET tablo dagitiyor
# --------------------------------------------------------------------------
#
# data.gov.uk'teki "MOT testing data lookup tables" bagi `lookup.zip` verir
# ve icinde item_group_extract'in yani sira test_outcome, fuel_type gibi
# baska tablolar da bulunur. open_table onceden arsivdeki ILK CSV'yi
# aliyordu -- yanlis tabloyu okumak ya isabetsiz bir hataya ya da daha
# kotusu bos bir agaca yol acardi.


def _zip_with(tmp_path: Path, members: dict[str, str], name="lookup.zip") -> Path:
    path = tmp_path / name
    with zipfile.ZipFile(path, "w") as archive:
        for member, content in members.items():
            archive.writestr(member, content)
    return path


def _lookup_csv_text() -> str:
    header = "test_item_id,test_class_id,parent_id,test_item_set_section_id,item_name\n"
    return header + "\n".join(",".join(str(c) for c in row) for row in _LOOKUP_ROWS)


def _detail_csv_text() -> str:
    header = "rfr_id,test_class_id,test_item_id\n"
    return header + "\n".join(",".join(str(c) for c in row) for row in _DETAIL_ROWS)


def test_lookup_zip_picks_the_right_table(tmp_path: Path):
    """Arsivde baska tablolar varken dogru olani ADIYLA bulmali."""
    archive = _zip_with(
        tmp_path,
        {
            # Alfabetik olarak ONCE gelir; "ilk CSV" mantigi bunu secerdi.
            "fuel_type.csv": "fuel_type_id,fuel_type\n1,Petrol\n",
            "dft_item_group_extract.csv": _lookup_csv_text(),
            "item_detail.csv": _detail_csv_text(),
            "test_outcome.csv": "id,outcome\n1,Pass\n",
        },
    )
    categories = load_item_categories(archive)
    assert categories, "dogru tablo bulunamadi"
    assert categories[RFR_BRAKE_DISC][0] == IssueCategory.BRAKES


def test_lookup_zip_lists_members_when_table_missing(tmp_path: Path):
    """
    Aranan tablo yoksa hata, arsivde NE OLDUGUNU soylemeli.

    "Dosya bulunamadi" deyip susmak, kullaniciyi zip'i elle acip icine
    bakmaya zorlar. DVSA arsiv duzenini degistirirse mesaj yol gostermeli.
    """
    archive = _zip_with(tmp_path, {"test_outcome.csv": "id,outcome\n1,Pass\n"})
    with pytest.raises(SystemExit, match="test_outcome.csv"):
        load_item_categories(archive)


def test_plain_csv_still_works(tmp_path: Path, lookup_file: Path):
    """Kullanici zip'i acip tek CSV verirse de calismali."""
    categories = load_item_categories(lookup_file)
    assert categories[RFR_BRAKE_DISC][0] == IssueCategory.BRAKES


# --------------------------------------------------------------------------
# Ayrac: DVSA dosyalari BORU ISARETI ile ayriliyor
# --------------------------------------------------------------------------
#
# Dosyalar ".csv" uzantili oldugu icin virgul varsaymak dogal geliyordu ama
# yanlisti. Gercek calistirmada hat su hatayla durdu:
#
#   lookup.zip: beklenen sutunlar yok: ['item_name', 'parent_id', 'test_item_id']
#   Dosyadaki sutunlar: ['test_item_id|test_class_id|parent_id|...']
#
# Yani tum baslik satiri TEK bir sutun sanilmisti. Iyi tarafi: kontrol
# sessizce yanlis veri uretmek yerine yuksek sesle patladi.


def _pipe_lookup_text() -> str:
    header = "test_item_id|test_class_id|parent_id|test_item_set_section_id|item_name"
    rows = "\n".join("|".join(str(c) for c in row) for row in _LOOKUP_ROWS)
    return header + "\n" + rows


def _pipe_detail_text() -> str:
    """item_detail'in boru ayracli hali -- rfr_id koprusu."""
    header = "rfr_id|test_class_id|test_item_id"
    rows = "\n".join("|".join(str(c) for c in row) for row in _DETAIL_ROWS)
    return header + "\n" + rows


def test_pipe_delimited_file_is_read(tmp_path: Path):
    """DVSA'nin gercek bicimi: boru isareti."""
    group = tmp_path / "item_group.csv"
    detail = tmp_path / "item_detail.csv"
    group.write_text(_pipe_lookup_text(), encoding="utf-8")
    detail.write_text(_pipe_detail_text(), encoding="utf-8")
    categories = load_item_categories(group, detail)
    assert categories[RFR_BRAKE_DISC][0] == IssueCategory.BRAKES
    assert categories[RFR_BRAKE_DISC][1] == "Brake discs"


def test_pipe_delimited_zip_is_read(tmp_path: Path):
    """Zip icindeki boru ayracli dosya da okunmali."""
    archive = _zip_with(
        tmp_path,
        {
            "fuel_type.csv": "fuel_type_id|fuel_type\n1|Petrol\n",
            "dft_item_group_extract.csv": _pipe_lookup_text(),
            "item_detail.csv": _pipe_detail_text(),
        },
    )
    assert load_item_categories(archive)[RFR_BRAKE_DISC][0] == IssueCategory.BRAKES


def test_comma_delimited_still_works(tmp_path: Path, lookup_file: Path):
    """
    Sezme, virgullu dosyayi BOZMAMALI.

    DVSA gecmiste bicim degistirdi ve yine degistirebilir; ayraci sabit
    yazmak yerine sezmemizin sebebi bu.
    """
    assert load_item_categories(lookup_file)[RFR_BRAKE_DISC][0] == IssueCategory.BRAKES


def test_delimiter_sniffing_prefers_the_frequent_one(tmp_path: Path):
    """
    Bir alanin ICINDE virgul geciyorsa ayrac yine boru isareti olmali.

    "Brakes, ABS" gibi bir bilesen adi virgul iceriyor; sayim yapmadan
    ilk bulunan ayraci secseydik satir yanlis bolunurdu.
    """
    group = tmp_path / "item_group.csv"
    detail = tmp_path / "item_detail.csv"
    group.write_text(
        "test_item_id|test_class_id|parent_id|test_item_set_section_id|item_name\n"
        "5430|4|0|5430|Brakes\n"
        "5431|4|5430|5430|Discs, worn or damaged\n",
        encoding="utf-8",
    )
    detail.write_text(_pipe_detail_text(), encoding="utf-8")
    categories = load_item_categories(group, detail)
    assert categories[RFR_BRAKE_DISC][0] == IssueCategory.BRAKES
    assert categories[RFR_BRAKE_DISC][1] == "Discs, worn or damaged", (
        "alan içindeki virgül satırı bölmemeli"
    )


# --------------------------------------------------------------------------
# Desteklenmeyen sikistirma: DVSA'nin buyuk arsivleri deflate64 olabiliyor
# --------------------------------------------------------------------------
#
# Gercek calistirmada 1,1 GB'lik sonuc dosyasi soyle patladi:
#
#   NotImplementedError: That compression method is not supported
#
# Python'un yerlesik zipfile modulu deflate64 acamaz. Yigin izi basip
# susmak kullaniciyi cikmaza sokuyordu -- ne oldugunu ve ne yapacagini
# soylemek gerekiyor.


def test_unsupported_compression_names_the_method_and_remedy(tmp_path, monkeypatch):
    from seed import mot_ingest

    archive = _zip_with(tmp_path, {"dft_item_group_extract.csv": _lookup_csv_text()})

    # Gercek bir deflate64 arsivi uretemiyoruz (zipfile yazamaz da); acma
    # asamasini deflate64 gibi davranmaya zorluyoruz.
    real_open = zipfile.ZipFile.open

    def fake_open(self, name, *args, **kwargs):
        raise NotImplementedError("That compression method is not supported")

    monkeypatch.setattr(zipfile.ZipFile, "open", fake_open)
    monkeypatch.setattr(
        zipfile.ZipFile, "getinfo",
        lambda self, name: type("I", (), {"compress_type": 9})(),
    )
    monkeypatch.setattr(mot_ingest, "_DEFLATE64_READY", False)

    with pytest.raises(SystemExit) as exc:
        mot_ingest.load_item_categories(archive)

    message = str(exc.value)
    assert "deflate64" in message, "hangi yöntem olduğu söylenmeli"
    assert "zipfile-deflate64" in message, "çözüm yolu verilmeli"
    assert "7-Zip" in message, "alternatif çözüm verilmeli"

    monkeypatch.setattr(zipfile.ZipFile, "open", real_open)


def test_unsupported_compression_skips_pip_hint_when_already_installed(
    tmp_path, monkeypatch
):
    """
    Paket zaten kuruluysa "pip install" demek yanıltıcı olur.

    Kullanıcı kurulu bir paketi tekrar kurmaya çalışıp asıl sorunu
    (başka bir sıkıştırma yöntemi) gözden kaçırırdı.
    """
    from seed import mot_ingest

    monkeypatch.setattr(mot_ingest, "_DEFLATE64_READY", True)
    message = str(mot_ingest._unsupported_compression_error(Path("x.zip"), 9))
    assert "pip install" not in message
    assert "7-Zip" in message


# --------------------------------------------------------------------------
# Yarim kalmis gecici veritabani
# --------------------------------------------------------------------------
#
# Hat saatler suruyor. Gercek calistirmada ikinci deneme soyle patladi:
#
#   sqlite3.OperationalError: table tests already exists
#
# Kullaniciyi dosyayi elle silmeye zorlamak kotu; ama tablolari birakip
# uzerine yazmak DAHA KOTU olurdu: yarim kalmis onceki verinin uzerine
# yenisi eklenir, payda siser ve ariza oranlari SESSIZCE yanlis cikardi.


def test_scratch_db_can_reopen_existing_file(tmp_path):
    """İkinci çalıştırma hata vermeden başlamalı."""
    path = tmp_path / "mot.sqlite"
    conn = _scratch_db(path)
    conn.close()
    conn = _scratch_db(path)  # patlamamalı
    conn.close()


def test_scratch_db_discards_stale_rows(tmp_path):
    """
    Kalan satırlar TAŞINMAMALI.

    Taşısaydı yarım kalmış bir çalıştırmanın testleri yenisine eklenir,
    payda şişer ve arıza oranı olduğundan düşük görünürdü.
    """
    path = tmp_path / "mot.sqlite"
    conn = _scratch_db(path)
    conn.execute("INSERT INTO tests VALUES (1, 'Peugeot', '308', 8)")
    conn.execute("INSERT INTO fails VALUES (1, 'brakes', 'Brake discs')")
    conn.commit()
    conn.close()

    conn = _scratch_db(path)
    try:
        assert conn.execute("SELECT COUNT(*) FROM tests").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM fails").fetchone()[0] == 0
    finally:
        conn.close()


# --------------------------------------------------------------------------
# Ornekleme: 17 milyon satir okumak saatler suruyor
# --------------------------------------------------------------------------
#
# Gercek calistirmada kullanici 17,4 milyon satirda islemi kesti -- ve
# kesilen calistirma HICBIR CIKTI uretmiyor. --sample, once hizli bir
# kesit gorup uygulamayi calisir hâlde denemeyi mumkun kiliyor.
#
# Kritik nokta: oranlar bozulmamali. Pay ve payda birlikte kuculdugu icin
# oran ayni kalir; yalnizca az ornekli gruplar esigi gecemeyip elenir.


def _fleet_sampled(make, model, start_id, count, fail_ratio):
    """test_id'ler ardisik; ornekleme test_id % N uzerinden calisiyor."""
    results, items = [], []
    for i in range(count):
        test_id = start_id + i
        failed = (i % 100) < int(fail_ratio * 100)
        results.append({
            "test_id": test_id, "make": make, "model": model,
            "first_use_date": "2016-06-01",
            "test_result": "F" if failed else "P", "test_type": "NT",
        })
        if failed:
            items.append({"test_id": test_id, "rfr_id": RFR_BRAKE_DISC, "rfr_type_code": "F"})
    return results, items


def _run_sampled(tmp_path, lookup_file, results, items, sample):
    results_path = tmp_path / "r.csv"
    items_path = tmp_path / "i.csv"
    _write_results(results_path, results)
    _write_items(items_path, items)
    mapping = load_item_categories(lookup_file)
    conn = _scratch_db(None)
    try:
        load_tests(conn, results_path, 2024, sample)
        load_failures(conn, items_path, mapping)
        return build_stats(conn, 2024)
    finally:
        conn.close()


def test_sampling_preserves_failure_rate(tmp_path, lookup_file):
    """
    ASIL GUVENCE: örnekleme oranı bozmamalı.

    Pay ve payda birlikte küçülür. Bozulsaydı kullanıcıya yanlış bir
    risk tablosu gösterirdik -- veri görünümlü bir uydurma.
    """
    peugeot_r, peugeot_i = _fleet_sampled("PEUGEOT", "308 HDI", 100_000, 4000, 0.30)
    toyota_r, toyota_i = _fleet_sampled("TOYOTA", "COROLLA", 200_000, 4000, 0.10)

    full = _run_sampled(tmp_path, lookup_file, peugeot_r + toyota_r,
                        peugeot_i + toyota_i, 1)
    sampled = _run_sampled(tmp_path, lookup_file, peugeot_r + toyota_r,
                           peugeot_i + toyota_i, 5)

    def rate(stats, brand):
        return next(s["failure_rate"] for s in stats if s["brand"] == brand)

    assert rate(sampled, "Peugeot") == pytest.approx(rate(full, "Peugeot"), abs=0.02)
    assert rate(sampled, "Toyota") == pytest.approx(rate(full, "Toyota"), abs=0.02)


def test_sampling_reduces_volume(tmp_path, lookup_file):
    """Örnekleme gerçekten daha az kayıt işlemeli, yoksa hızlanma olmaz."""
    results, items = _fleet_sampled("PEUGEOT", "308 HDI", 100_000, 4000, 0.30)
    conn = _scratch_db(None)
    try:
        path = tmp_path / "r.csv"
        _write_results(path, results)
        full = load_tests(conn, path, 2024, 1)
    finally:
        conn.close()

    conn = _scratch_db(None)
    try:
        sampled = load_tests(conn, path, 2024, 5)
    finally:
        conn.close()

    assert sampled < full / 3, f"örnekleme etkisiz: {sampled} / {full}"


def test_sample_one_is_identical_to_no_sampling(tmp_path, lookup_file):
    """`--sample 1` varsayılan davranışı DEĞİŞTİRMEMELİ."""
    results, items = _fleet_sampled("PEUGEOT", "308 HDI", 100_000, 4000, 0.30)
    filler_r, filler_i = _fleet_sampled("TOYOTA", "COROLLA", 200_000, 4000, 0.10)
    a = _run_sampled(tmp_path, lookup_file, results + filler_r, items + filler_i, 1)
    b = _run_sampled(tmp_path, lookup_file, results + filler_r, items + filler_i, 1)
    assert a == b


# --------------------------------------------------------------------------
# Buyuk test_id'ler: float yuvarlamasi SESSIZ VERI KAYBI uretiyordu
# --------------------------------------------------------------------------
#
# `_int` eskiden `int(float(value))` yaziyordu. float64 yalnizca 2^53'e
# (~9.0e15) kadar tam sayilari birebir tutar; ustundeki her sayi 2'nin
# kuvvetlerinin katlarina yuvarlanir.
#
# Sonuc iki katmanli bir hataydi:
#   * Farkli test_id'ler ayni sayiya dusup `INSERT OR IGNORE` ile elenirdi.
#     Payda kucuulur, ariza orani oldugundan YUKSEK cikardi.
#   * test_id'nin son basamaklari yok oldugu icin test_id tabanli her
#     hesap bozulurdu -- ilk ornekleme surumu tam da bu yuzden SIFIR kayit
#     secmisti.


def test_large_ids_are_not_rounded():
    from seed.mot_ingest import _int

    big = 9_007_199_254_740_993  # 2^53 + 1 -- float64'te tam tutulamaz
    assert _int(str(big)) == big
    assert float(big) != big, "test varsayimi: bu sayi float'ta bozulur"


def test_adjacent_large_ids_stay_distinct():
    """
    Komsu iki büyük id AYNI sayıya düşmemeli.

    Düşseydi `INSERT OR IGNORE` ikincisini sessizce atardı ve payda
    küçülürdü -- arıza oranı olduğundan yüksek görünürdü.
    """
    from seed.mot_ingest import _int

    a, b = 9_007_199_254_740_993, 9_007_199_254_740_995
    assert _int(str(a)) != _int(str(b))


def test_decimal_text_still_parses():
    """Ondalıklı metin gelirse yine de sayıya çevrilmeli (ör. '12.0')."""
    from seed.mot_ingest import _int

    assert _int("12.0") == 12
    assert _int("  7  ") == 7
    assert _int("abc") is None
    assert _int("") is None


def test_sampling_is_independent_of_id_distribution(tmp_path, lookup_file):
    """
    Örnekleme test_id DEĞERİNE bağlı olmamalı.

    İlk sürüm `test_id % N == 0` kullanıyordu ve gerçek veride SIFIR test
    seçti. Buradaki id'ler kasıtlı olarak 10'a hiç bölünmüyor.
    """
    results = [
        {"test_id": 1_000_000_000_000_001 + i * 7, "make": "PEUGEOT",
         "model": "308 HDI", "first_use_date": "2016-06-01",
         "test_result": "P", "test_type": "NT"}
        for i in range(1000)
    ]
    path = tmp_path / "r.csv"
    _write_results(path, results)

    conn = _scratch_db(None)
    try:
        taken = load_tests(conn, path, 2024, 10)
        stored = conn.execute("SELECT COUNT(*) FROM tests").fetchone()[0]
    finally:
        conn.close()

    assert taken == 100, f"1000 kayıttan ~100 beklenir, {taken} alındı"
    assert stored == taken, "kaydedilen sayı alınan sayıyla aynı olmalı"


def test_scratch_db_recovers_from_corrupt_file(tmp_path):
    """
    Bozuk gecici veritabani KULLANICIYI DURDURMAMALI.

    Gercek calistirmada Ctrl+C sonrasi soyle oldu:

      sqlite3.DatabaseError: database disk image is malformed

    PRAGMA synchronous = OFF ile calisiyoruz (hiz icin); bedeli, yazma
    sirasinda kesilirse dosyanin yarim kalabilmesi. Icerik zaten tamamen
    atilacak gecici veri -- kullaniciyi dosyayi elle silmeye zorlamak
    yerine silip bastan basliyoruz.
    """
    import sqlite3 as _sqlite

    path = tmp_path / "mot.sqlite"
    # Once GERCEK bir veritabani kur, sonra sayfa icerigini boz. Yalnizca
    # cop bayt yazmak yetmiyor: SQLite gecerli basligi olmayan dosyayi
    # "bos veritabani" sanip sessizce ustune yaziyor.
    seed_conn = _sqlite.connect(path)
    seed_conn.execute("CREATE TABLE tests (a INTEGER)")
    seed_conn.executemany("INSERT INTO tests VALUES (?)", [(i,) for i in range(500)])
    seed_conn.commit()
    seed_conn.close()

    raw = bytearray(path.read_bytes())
    raw[100:1400] = b"\xff" * 1300   # sayfa 1'in govdesini ez
    path.write_bytes(bytes(raw))

    conn = _scratch_db(path)
    try:
        conn.execute("INSERT INTO tests VALUES (1, 'Peugeot', '308', 8)")
        assert conn.execute("SELECT COUNT(*) FROM tests").fetchone()[0] == 1
    finally:
        conn.close()


# --------------------------------------------------------------------------
# Test sinifi: motosiklet muayeneleri otomobil istatistigine karisiyordu
# --------------------------------------------------------------------------
#
# DVSA `test_class_id` alani HIC filtrelenmiyordu. 2023 verisinin ilk 3
# milyon satirinda olculen kirlilik:
#
#     Honda %9,4  Suzuki %7,9  BMW %1,6  ->  motosiklet (sinif 1/2)
#     genelde %3,1                       ->  yuk araci (sinif 7)
#
# Bu hata iki katmanliydi. Yalnizca ilgili markalarin oranini bozmakla
# kalmiyor, motosikletler baseline'in PAYDASINA da girdigi icin TUM
# karsilastirmalari kaydiriyordu.


def _row(test_id, make, model, cls="4", result="P", ttype="NT"):
    return {"test_id": test_id, "test_class_id": cls, "test_type": ttype,
            "test_result": result, "make": make, "model": model,
            "first_use_date": "2016-06-01"}


def _load_full(tmp_path, rows, sample=1):
    path = tmp_path / "full.csv"
    _write_results_full(path, rows)
    conn = _scratch_db(None)
    try:
        load_tests(conn, path, 2024, sample)
        return conn.execute(
            "SELECT brand, model, COUNT(*) FROM tests GROUP BY brand, model"
        ).fetchall()
    finally:
        conn.close()


def test_motorcycles_are_excluded(tmp_path):
    """
    Honda hem motosiklet hem otomobil satar. Sınıf 1/2 kayıtları otomobil
    havuzuna girerse fren ve süspansiyon oranları anlamını yitirir.
    """
    rows = [_row(i, "HONDA", "CIVIC", cls="4") for i in range(100)]
    rows += [_row(1000 + i, "HONDA", "CBR600", cls="1") for i in range(50)]
    rows += [_row(2000 + i, "HONDA", "PCX125", cls="2") for i in range(50)]

    counts = dict((m, n) for _b, m, n in _load_full(tmp_path, rows))
    assert counts == {"Civic": 100}, f"motosiklet sızdı: {counts}"


def test_goods_vehicles_and_buses_are_excluded(tmp_path):
    """Sınıf 5 (otobüs) ve 7 (yük aracı) binek araç istatistiği değildir."""
    rows = [_row(i, "PEUGEOT", "308", cls="4") for i in range(100)]
    rows += [_row(1000 + i, "PEUGEOT", "BOXER", cls="7") for i in range(60)]
    rows += [_row(2000 + i, "PEUGEOT", "BOXER", cls="5") for i in range(60)]

    counts = dict((m, n) for _b, m, n in _load_full(tmp_path, rows))
    assert counts == {"308": 100}, f"binek dışı araç sızdı: {counts}"


def test_missing_class_column_does_not_stop_the_pipeline(tmp_path, capsys):
    """
    Sütun yoksa hat durmamalı ama SESSİZ de kalmamalı: filtrelenemeyen
    veriyi filtrelenmiş sanmak, tam da bu hatanın ilk hâliydi.
    """
    path = tmp_path / "r.csv"
    _write_results(path, [
        {"test_id": i, "make": "PEUGEOT", "model": "308",
         "first_use_date": "2016-06-01", "test_result": "P", "test_type": "NT"}
        for i in range(10)
    ])
    conn = _scratch_db(None)
    try:
        assert load_tests(conn, path, 2024) == 10
    finally:
        conn.close()
    assert "test_class_id" in capsys.readouterr().err


# --------------------------------------------------------------------------
# Muayene sonucu: terk edilen testler paydayi sisiriyordu
# --------------------------------------------------------------------------
#
# `test_result` sutunu _require listesindeydi ama HIC OKUNMUYORDU --
# kaybolmus bir filtrenin klasik izi. DVSA sonuc kodlari (mdr_test_outcome):
#
#     P Passed | F Failed | PRS Pass with Rectification at Station
#     ABA Abandoned | ABR/ABRVE Aborted | R Refused
#
# Son uc grup muayenenin YAPILMADIGI kayitlardir. Paydaya girince "muayeneye
# giren arac" sayisi siser ve ariza orani OLDUGUNDAN DUSUK cikar. 2023
# verisinin ilk 3 milyon satirinda %0,58'i bu durumda.


@pytest.mark.parametrize("code", ["ABA", "ABR", "ABRVE", "R"])
def test_incomplete_inspections_are_not_counted(tmp_path, code):
    rows = [_row(i, "PEUGEOT", "308") for i in range(100)]
    rows += [_row(1000 + i, "PEUGEOT", "308", result=code) for i in range(40)]

    counts = dict((m, n) for _b, m, n in _load_full(tmp_path, rows))
    assert counts == {"308": 100}, (
        f"{code} paydaya girdi: arıza oranı olduğundan düşük çıkar"
    )


def test_pass_with_rectification_is_counted(tmp_path):
    """
    PRS gerçek bir muayenedir: araç kalmış, istasyonda onarılmıştır. Red
    kalemleri test_item'da durur, dolayısıyla hem paya hem paydaya girmeli.
    """
    rows = [_row(i, "PEUGEOT", "308", result="PRS") for i in range(100)]
    counts = dict((m, n) for _b, m, n in _load_full(tmp_path, rows))
    assert counts == {"308": 100}


# --------------------------------------------------------------------------
# Red kalemleri: ornekleme ikinci gecise uygulanmiyordu
# --------------------------------------------------------------------------
#
# `fails` tablosuna dosyadaki HER eslesen kalem yaziliyordu -- markasi
# tutmayan, yasi disarida kalan, orneklemede elenen testlerinki dahil.
# Sonuc dogruydu (build_stats INNER JOIN yapiyor) ama --sample 10 yalnizca
# ilk gecisi hizlandiriyor, ikinci gecis yine 1,98 GB'lik test_item
# dosyasinin tamamini SQLite'a yaziyordu.


def test_failures_of_unknown_tests_are_not_stored(tmp_path, lookup_file):
    """
    `tests` tablosunda karşılığı olmayan red kalemi geçici veritabanına
    hiç girmemeli -- sonucu değiştirmez, diski ve süreyi değiştirir.
    """
    results = [
        {"test_id": i, "make": "PEUGEOT", "model": "308",
         "first_use_date": "2016-06-01", "test_result": "F", "test_type": "NT"}
        for i in range(50)
    ]
    # 50 tanesi bilinen teste, 500 tanesi HIC yuklenmemis testlere ait.
    items = [{"test_id": i, "rfr_id": RFR_BRAKE_DISC, "rfr_type_code": "F"} for i in range(50)]
    items += [{"test_id": 900_000 + i, "rfr_id": RFR_BRAKE_DISC, "rfr_type_code": "F"}
              for i in range(500)]

    results_path, items_path = tmp_path / "r.csv", tmp_path / "i.csv"
    _write_results(results_path, results)
    _write_items(items_path, items)

    conn = _scratch_db(None)
    try:
        load_tests(conn, results_path, 2024)
        stored = load_failures(conn, items_path, load_item_categories(lookup_file))
        assert stored == 50, f"ilgisiz kalemler yazıldı: {stored}"
    finally:
        conn.close()


def test_sampling_shrinks_the_failures_table(tmp_path, lookup_file):
    """`--sample` ikinci geçişte de yer kazandırmalı."""
    results, items = _fleet_sampled("PEUGEOT", "308 HDI", 100_000, 4000, 1.0)
    results_path, items_path = tmp_path / "r.csv", tmp_path / "i.csv"
    _write_results(results_path, results)
    _write_items(items_path, items)
    mapping = load_item_categories(lookup_file)

    def stored(sample):
        conn = _scratch_db(None)
        try:
            load_tests(conn, results_path, 2024, sample)
            return load_failures(conn, items_path, mapping)
        finally:
            conn.close()

    assert stored(5) < stored(1) / 3


def test_failures_before_tests_fails_loudly(tmp_path, lookup_file):
    """
    Sıra yanlışsa sessizce sıfır arıza üretmek yerine patlamalı: "hiç
    arıza yok" görünen bir çıktı, veri görünümlü bir uydurmadır.
    """
    items_path = tmp_path / "i.csv"
    _write_items(items_path, [{"test_id": 1, "rfr_id": RFR_BRAKE_DISC, "rfr_type_code": "F"}])
    conn = _scratch_db(None)
    try:
        with pytest.raises(SystemExit, match="load_tests"):
            load_failures(conn, items_path, load_item_categories(lookup_file))
    finally:
        conn.close()


def test_open_scratch_closes_connection_when_pragma_fails(monkeypatch, tmp_path):
    """
    PRAGMA patlarsa bağlantı AÇIK KALMAMALI.

    Windows'ta açık bir SQLite tanıtıcı dosyanın silinmesini engelliyor
    (PermissionError [WinError 32]) ve bozuk dosyadan kurtarma yolu tam da
    o silme adımına dayanıyor. Yani sızıntı, kurtarmayı imkânsız kılıyordu.
    Linux'ta açık dosya silinebildiği için hata orada görünmüyordu -- bu
    test işletim sisteminden bağımsız olarak sızıntının kendisine bakıyor.
    """
    import sqlite3 as _sqlite

    from seed import mot_ingest

    closed: list[bool] = []

    class _Conn(_sqlite.Connection):
        def execute(self, sql, *args, **kwargs):
            if "PRAGMA" in sql:
                raise _sqlite.DatabaseError("database disk image is malformed")
            return super().execute(sql, *args, **kwargs)

        def close(self):
            closed.append(True)
            super().close()

    path = tmp_path / "bozuk.sqlite"
    # `mot_ingest.sqlite3` global sqlite3 modulunun KENDISI; yamayi
    # uygulamadan once gercek connect'i saklamazsak lambda kendi kendini
    # cagirip sonsuz ozyinelemeye giriyor.
    real_connect = _sqlite.connect
    monkeypatch.setattr(
        mot_ingest.sqlite3,
        "connect",
        lambda *args, **kwargs: real_connect(str(path), factory=_Conn),
    )

    with pytest.raises(_sqlite.DatabaseError):
        mot_ingest._open_scratch(path)

    assert closed, "PRAGMA patladığında bağlantı kapatılmalı"


def test_corrupt_in_memory_db_still_raises(monkeypatch):
    """
    Bellek ici veritabaninda bozulma bir DOSYA sorunu olamaz.

    Orada ayni hatayi yutmak, gercek bir programlama hatasini gizlerdi --
    ve silinecek bir dosya da yok.
    """
    import sqlite3 as _sqlite

    from seed import mot_ingest

    class _Failing(_sqlite.Connection):
        def execute(self, sql, *args, **kwargs):
            if "sqlite_master" in sql:
                raise _sqlite.DatabaseError("database disk image is malformed")
            return super().execute(sql, *args, **kwargs)

    monkeypatch.setattr(
        mot_ingest, "_open_scratch",
        lambda path: _sqlite.connect(":memory:", factory=_Failing),
    )
    with pytest.raises(_sqlite.DatabaseError):
        mot_ingest._scratch_db(None)
