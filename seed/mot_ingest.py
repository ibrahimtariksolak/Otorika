"""
UK MOT verisinden marka/model/yas bazli ariza orani cikarir.

KAYNAK VE LISANS
----------------
DVSA "MOT Anonymised Data" -- https://open.data.dvsa.gov.uk/mot-anonymised/
Open Government Licence v3.0 altinda yayimlanir: ticari kullanim dahil
serbest, ANCAK ATIF ZORUNLUDUR. Uretilen her kayit `source_note` alaninda
atfi tasir; bu yuzden o alan veritabaninda nullable degildir.

VERI NE SOYLER, NE SOYLEMEZ
---------------------------
MOT yol guvenligi muayenesidir. Fren, suspansiyon, direksiyon, aydinlatma,
korozyon ve emisyon hakkinda gercek olcum verir. Motor ici ve sanziman
hakkinda HICBIR SEY soylemez (bkz. seed/mot_config.py). Bu yuzden NHTSA
hattinin yerine degil, tam da onun zayif oldugu yerde tamamlayicisidir --
ve tersi de dogru: NHTSA sikayet, MOT olcumdur.

NEDEN SQLITE
------------
Iki dosyayi birlestirmek gerekiyor:
    test_result : her muayene (arac, marka, model, ilk tescil, sonuc)
    test_item   : her red sebebi (test_id -> bilesen)
Bir yillik veri ~30 milyon muayene. test_id -> (marka, model, yas)
esleme tablosunu RAM'de tutmak birkac GB eder. SQLite'i gecici calisma
alani olarak kullaniyoruz: stdlib, ek bagimlilik yok, join'i diskte yapar.

BASELINE
--------
Her kayit, AYNI YAS grubundaki TUM araclarin ayni kategorideki ortalama
ariza oranini da tasir. "%18 frenden kaldi" tek basina anlamsizdir;
ortalama %12 ise kotu, %25 ise iyidir. Baseline'siz oran yayinlamak
kullaniciyi yanlis yonlendirmenin en kolay yoludur.

Kullanim:
    python -m seed.mot_ingest \\
        --results dft_test_result_2024.csv \\
        --items   dft_test_item_2024.csv \\
        --lookup  dft_item_group_extract.csv \\
        --data-year 2024
"""
from __future__ import annotations

import argparse
import csv
import json
import sqlite3
import sys
import zipfile
from contextlib import contextmanager
from datetime import date
from itertools import chain
from pathlib import Path
from typing import Any, Iterator

from app.services.issue_category import CATEGORY_LABELS_TR, IssueCategory
from seed.mot_config import (
    BRAND_MAP,
    EXCLUDED_SECTIONS,
    SECTION_TO_CATEGORY,
    normalize_model,
)

OUTPUT_FILE = Path(__file__).parent / "mot_stats.json"

SOURCE_NOTE = (
    "Kaynak: DVSA MOT Anonymised Data (Birleşik Krallık zorunlu araç "
    "muayenesi). Open Government Licence v3.0 — © Crown copyright. "
    "Veri Birleşik Krallık pazarına aittir."
)

# Yayinlanabilirlik esikleri. Ikisi de kasitli olarak yuksek: az veriden
# uretilen bir oran, veri gorunumlu bir uydurmadir.
MIN_TESTS_PER_GROUP = 30      # bir (marka, model, yas) grubu icin en az test
MIN_TESTS_FOR_BASELINE = 500  # bir yas grubunun baseline'i icin en az test

#: MOT test sinifi -- DVSA `test_class_id` alani.
#
# 1, 2 : motosiklet ve motosiklet+sepet
# 3    : uc tekerlekli hafif arac (<=450 kg)
# 4    : BINEK ARAC ve <=3.000 kg hafif ticari  <-- Otorika'nun ilgilendigi sinif
# 5    : 13+ koltuklu ozel otobus
# 7    : 3.000-3.500 kg yuk araci
#
# Bu filtre onceden HIC YOKTU ve sessiz bir karisim uretiyordu: ayni marka
# adi altinda motosiklet ve otomobil muayeneleri ayni havuza giriyordu.
# 2023 verisinin ilk 3 milyon satirinda olculen kirlilik:
#
#     Honda    %9,4 motosiklet      Suzuki  %7,9 motosiklet
#     BMW      %1,6 motosiklet      genel   %3,1 sinif 7 (yuk araci)
#
# Motosikletin fren ve suspansiyon ariza profili otomobilinkine benzemez;
# ustelik bu kayitlar baseline'in paydasina da giriyordu, yani yalnizca
# ilgili markalari degil TUM karsilastirmalari kaydiriyordu.
PASSENGER_CAR_TEST_CLASS = "4"

#: TAMAMLANMIS muayene sonuclari -- DVSA `test_result` alani.
#
# P    Passed
# F    Failed
# PRS  Pass with Rectification at Station (arac kaldi, yerinde onarildi --
#      red kalemleri test_item'da duruyor, dolayisiyla ariza sayilmasi dogru)
#
# Disarida birakilanlar: ABA (Abandoned), ABR/ABRVE (Aborted), R (Refused).
# Bunlar muayenenin YAPILMADIGI kayitlardir. Paydaya girerlerse "muayeneye
# giren arac" sayisi sisip ariza orani OLDUGUNDAN DUSUK cikar.
#
# `test_result` sutunu _require listesinde vardi ama HIC OKUNMUYORDU --
# kaybolmus bir filtrenin klasik izi.
COMPLETED_RESULTS = frozenset({"P", "F", "PRS"})

csv.field_size_limit(1_000_000)


# --------------------------------------------------------------------------
# Dosya okuma
# --------------------------------------------------------------------------


#: `zipfile` modulunun tanidigi sikistirma yontemleri -- hata mesajinda
#: numarayi degil ADINI gostermek icin.
_COMPRESSION_NAMES = {
    0: "stored (sıkıştırmasız)",
    8: "deflate",
    9: "deflate64",
    12: "bzip2",
    14: "lzma",
    93: "zstd",
    95: "xz",
    98: "ppmd",
}

# DVSA'nin buyuk arsivleri DEFLATE64 ile sikistirilmis olabiliyor: 4 GB'i
# asan iceriklerde bazi Windows araclarinin sectigi yontem bu. Python'un
# yerlesik `zipfile` modulu deflate64'u ACAMAZ ve su hatayi verir:
#
#   NotImplementedError: That compression method is not supported
#
# `zipfile-deflate64` paketi kuruluysa, import edilmesi `zipfile`i
# kendiliginden yamalar. Zorunlu bagimlilik yapmiyoruz: yalnizca bu veri
# hattini calistiranlar icin gerekli, uygulamanin calismasi icin degil.
try:  # pragma: no cover - ortama bagli
    import zipfile_deflate64  # noqa: F401

    _DEFLATE64_READY = True
except ImportError:  # pragma: no cover - ortama bagli
    _DEFLATE64_READY = False


def _unsupported_compression_error(path: Path, method: int) -> SystemExit:
    """Cozum yolunu SOYLEYEN hata. 'Desteklenmiyor' deyip susmak yetmez."""
    name = _COMPRESSION_NAMES.get(method, f"bilinmeyen ({method})")
    remedy = (
        "  pip install zipfile-deflate64\n"
        if method == 9 and not _DEFLATE64_READY
        else ""
    )
    return SystemExit(
        f"{path.name}: '{name}' sıkıştırması Python'un zipfile modülüyle "
        "açılamıyor.\n"
        f"{remedy}"
        "Alternatif: arşivi 7-Zip ile açıp içindeki .csv dosyasını doğrudan "
        "verin (hat düz CSV'yi de okur)."
    )


#: Denenecek ayraclar -- oncelik sirasiyla.
#
# DVSA dosyalari BORU ISARETI (|) ile ayrilir, virgul degil. Dosya adi
# ".csv" oldugu icin virgul varsaymak dogal geliyor ama yanlis: sonucta
# DictReader tum satiri TEK bir sutun sanip "beklenen sutunlar yok" diye
# patliyordu.
#
# Sabit olarak "|" yazmak yerine sezmeyi tercih ediyoruz: DVSA gecmiste
# bicim degistirdi ve yine degistirebilir. Sezme, dosya degisince hattin
# calismaya devam etmesini saglar.
_DELIMITERS = ("|", "\t", ";", ",")


def _sniff_delimiter(header: str) -> str:
    """Baslik satirinda en cok gecen ayraci secer."""
    counts = {d: header.count(d) for d in _DELIMITERS}
    best = max(_DELIMITERS, key=lambda d: counts[d])
    # Hicbiri yoksa virgule dus -- tek sutunlu dosya da gecerli olabilir.
    return best if counts[best] else ","


def _dict_reader(lines: Iterator[str]) -> csv.DictReader:
    """
    Ayraci basliktan sezip DictReader kurar.

    Baslik satiri OKUNUP GERI KONUR (`chain`): DictReader ilk satiri baslik
    olarak bekler, dolayisiyla sezme icin tuketilen satir kaybolmamali.
    """
    stream = iter(lines)
    header = next(stream, "")
    return csv.DictReader(
        chain([header], stream), delimiter=_sniff_delimiter(header)
    )


@contextmanager
def open_table(path: Path, member: str | None = None) -> Iterator[csv.DictReader]:
    """
    CSV'yi BASLIK ADINA gore okur, sutun sirasina gore DEGIL.

    DVSA dosyalarinin sutun duzeni yillar icinde degisti (2018 MOT reformu).
    Sira varsayimi yapan bir ayristirici sessizce yanlis veri uretir --
    en kotu hata turu. Basliga gore okumak, dosya degisince yuksek sesle
    patlamayi saglar.

    Ayrac da basliktan SEZILIR (bkz. _sniff_delimiter): DVSA boru isareti
    kullaniyor ama dosyalar ".csv" uzantili.

    [member] ZIP icinde HANGI dosyanin okunacagini secer (ad parcasi).
    Gerekli, cunku DVSA'nin `lookup.zip` arsivi TEK bir tablo degil, bir
    demet tablo icerir (item_group_extract, test_outcome, fuel_type...).
    Onceden ilk CSV aliniyordu; yanlis tabloyu okuyup "beklenen sutunlar
    yok" diye patlamak ya da daha kotusu sessizce bos sonuc uretmek
    mumkundu.
    """
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            names = [n for n in archive.namelist() if n.lower().endswith((".csv", ".txt"))]
            if not names:
                raise SystemExit(f"ZIP içinde CSV bulunamadı: {path}")
            if member:
                matches = [n for n in names if member.lower() in n.lower()]
                if not matches:
                    raise SystemExit(
                        f"{path.name} içinde '{member}' içeren dosya yok.\n"
                        f"Arşivdeki dosyalar: {names}\n"
                        "DVSA arşiv düzenini değiştirmiş olabilir; doğru "
                        "dosyayı çıkarıp --lookup ile doğrudan verebilirsiniz."
                    )
                names = matches
            info = archive.getinfo(names[0])
            try:
                handle = archive.open(names[0])
            except NotImplementedError:
                # "Desteklenmiyor" deyip yigin izi basmak kullaniciyi
                # cikmaza sokuyordu; hangi yontem oldugunu ve ne
                # yapacagini soyluyoruz.
                raise _unsupported_compression_error(path, info.compress_type) from None
            with handle:
                text = (line.decode("utf-8", errors="replace") for line in handle)
                yield _dict_reader(text)
    else:
        with path.open(encoding="utf-8", errors="replace", newline="") as handle:
            yield _dict_reader(handle)


def _require(reader: csv.DictReader, columns: set[str], path: Path) -> None:
    missing = columns - set(reader.fieldnames or [])
    if missing:
        raise SystemExit(
            f"{path.name}: beklenen sütunlar yok: {sorted(missing)}\n"
            f"Dosyadaki sütunlar: {reader.fieldnames}\n"
            "DVSA dosya düzenini değiştirmiş olabilir; seed/mot_ingest.py "
            "içindeki sütun adlarını güncelleyin."
        )


def _int(value: str | None) -> int | None:
    """
    Tam sayiya cevirir -- float uzerinden GECMEDEN.

    Eskiden `int(float(value))` yaziyordu ve bu SESSIZ VERI KAYBI uretiyordu:
    float64 yalnizca 2^53'e (~9.0e15) kadar tam sayilari birebir tutar.
    DVSA test_id degerleri bu esigi asabiliyor ve ustundeki her sayi 2'nin
    kuvvetlerinin katlarina yuvarlaniyor. Sonuc:

      * Farkli test_id'ler AYNI sayiya duşup `INSERT OR IGNORE` ile
        elenirdi -- payda kucuulur, ariza orani oldugundan YUKSEK cikardi.
      * Yuvarlanmis degerler test_id'nin son basamaklarini yok ettigi icin
        test_id tabanli her hesap (ornekleme dahil) bozulurdu.

    Once dogrudan int() deniyoruz; yalnizca ondalikli bir metin gelirse
    float'a dusuyoruz (ör. "12.0").
    """
    if not value:
        return None
    text = value.strip()
    if not text:
        return None
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return int(float(text))
    except ValueError:
        return None


def _year_of(value: str | None) -> int | None:
    """DVSA tarihleri YYYY-MM-DD ya da YYYYMMDD olabiliyor."""
    if not value:
        return None
    digits = value.strip().replace("-", "")[:4]
    year = _int(digits)
    if year is None or not (1950 <= year <= date.today().year + 1):
        return None
    return year


# --------------------------------------------------------------------------
# Bilesen agaci: rfr/test_item -> ust bolum -> Otorika kategorisi
# --------------------------------------------------------------------------


def _load_item_tree(path: Path) -> dict[int, tuple[IssueCategory, str]]:
    """
    item_group.csv'den test_item_id -> (kategori, bilesen adi).

    Dosya bir agac: her satirin parent_id'si var, kok satirlarin parent'i 0.
    Bir kalemin hangi kategoriye girdigini bulmak icin agacta yukari
    tirmanip ust bolumu buluyoruz ("Brake discs" -> "Brakes" -> BRAKES).
    """
    parents: dict[int, int] = {}
    names: dict[int, str] = {}

    # DVSA lookup'i `lookup.zip` olarak dagitiyor ve icinde birden fazla
    # tablo var; dogru olani ADIYLA seciyoruz. Kullanici zip'i acip tek
    # CSV'yi de verebilir -- o durumda member yok sayilir.
    with open_table(path, member="item_group") as reader:
        _require(reader, {"test_item_id", "parent_id", "item_name"}, path)
        for row in reader:
            item_id = _int(row.get("test_item_id"))
            parent_id = _int(row.get("parent_id"))
            name = (row.get("item_name") or "").strip()
            if item_id is None or parent_id is None or not name:
                continue
            # Ayni test_item_id birden fazla test_class icin tekrarlanir
            # (motosiklet/binek); adi ve ebeveyni ayni oldugu icin sorun yok.
            parents[item_id] = parent_id
            names[item_id] = name

    resolved: dict[int, tuple[IssueCategory, str]] = {}
    for item_id in names:
        # Agacta koke tirman. Dongu ihtimaline karsi adim siniri koyuyoruz.
        current = item_id
        for _ in range(20):
            parent = parents.get(current, 0)
            if parent == 0:
                break
            current = parent
        section = names.get(current, "")
        if section in EXCLUDED_SECTIONS:
            continue
        category = SECTION_TO_CATEGORY.get(section)
        if category is None:
            continue
        resolved[item_id] = (category, names[item_id])

    return resolved


def _load_rfr_map(path: Path) -> dict[int, int]:
    """
    item_detail.csv'den rfr_id -> test_item_id.

    BU ESLEME OLMADAN HAT SESSIZCE BOS CIKTI URETIYORDU.

    `test_item.csv`'deki `rfr_id` ("reason for rejection") ile
    `item_group.csv`'deki `test_item_id` AYRI KIMLIK UZAYLARIDIR. Gercek
    2023 verisinde olculdu:

        item_group.test_item_id : 0 - 25.129      (1.273 benzersiz)
        test_item.rfr_id        : 10.001 - 40.683 (1.153 benzersiz)
        kesisim                 : 0

    Yani rfr_id'yi dogrudan agacta aramak HER SATIRDA None donuyordu:
    "0 red sebebi alindi", ardindan "0 istatistik kaydi uretildi". Hat
    saatlerce calisip bos bir dosya yaziyordu.

    Kopru `item_detail.csv`: her red sebebini bir bilesene bagliyor.
    Sinif 4 (binek) satirlari tercih ediliyor -- ayni rfr_id birden fazla
    test sinifi icin tekrarlanabiliyor ve biz yalnizca binek muayenelerini
    sayiyoruz (bkz. PASSENGER_CAR_TEST_CLASS).
    """
    mapping: dict[int, int] = {}
    preferred: set[int] = set()

    with open_table(path, member="item_detail") as reader:
        _require(reader, {"rfr_id", "test_item_id"}, path)
        has_class = "test_class_id" in (reader.fieldnames or [])

        for row in reader:
            rfr_id = _int(row.get("rfr_id"))
            item_id = _int(row.get("test_item_id"))
            if rfr_id is None or item_id is None:
                continue

            is_car = (
                has_class
                and (row.get("test_class_id") or "").strip() == PASSENGER_CAR_TEST_CLASS
            )
            # Binek satiri her zaman kazanir; digerleri yalnizca bosluk doldurur.
            if is_car:
                mapping[rfr_id] = item_id
                preferred.add(rfr_id)
            elif rfr_id not in preferred:
                mapping.setdefault(rfr_id, item_id)

    return mapping


def load_item_categories(
    path: Path, detail_path: Path | None = None
) -> dict[int, tuple[IssueCategory, str]]:
    """
    rfr_id -> (kategori, bilesen adi).

    Iki tabloyu birlestirir:
        item_detail.csv : rfr_id -> test_item_id   (kopru)
        item_group.csv  : test_item_id -> agac -> ust bolum -> kategori

    [detail_path] yalnizca kullanici iki tabloyu AYRI dosyalar olarak
    verdiyse gerekir; `lookup.zip` ikisini de icerdigi icin normalde bos.
    """
    tree = _load_item_tree(path)
    rfr_to_item = _load_rfr_map(detail_path or path)

    resolved: dict[int, tuple[IssueCategory, str]] = {}
    for rfr_id, item_id in rfr_to_item.items():
        mapped = tree.get(item_id)
        if mapped is not None:
            resolved[rfr_id] = mapped

    if not resolved:
        # SESSIZ BOS CIKTI URETME. Buraya dusmek, iki tablonun
        # birbirine bagli olmadigi anlamina gelir; devam etmek saatlerce
        # calisip bos bir mot_stats.json yazmak demektir.
        raise SystemExit(
            "Hiçbir red sebebi (rfr_id) bir bileşen kategorisine eşlenemedi.\n"
            f"  item_group ağacı: {len(tree):,} kalem\n"
            f"  item_detail köprüsü: {len(rfr_to_item):,} rfr_id\n"
            "DVSA lookup düzenini değiştirmiş olabilir; seed/mot_ingest.py "
            "içindeki _load_rfr_map ve _load_item_tree sütun adlarını "
            "kontrol edin."
        )

    return resolved


# --------------------------------------------------------------------------
# Ana akis
# --------------------------------------------------------------------------


def _scratch_db(path: Path | None) -> sqlite3.Connection:
    """
    Bu calistirmaya ait BOS bir calisma alani acar.

    Onceki calistirmadan kalan tablolar DUSURULUR. Iki sebep var:

      1. Hat saatler suruyor ve arada bir sey patlarsa (indirme, sikistirma,
         disk) dosya yarim kaliyor. Ikinci denemede "table tests already
         exists" ile durmak, kullaniciyi dosyayi elle silmeye zorluyordu.
      2. Daha onemlisi: tablolari birakip uzerine yazsaydik yarim kalmis
         onceki verinin uzerine yenisi eklenirdi ve ariza oranlari SESSIZCE
         yanlis cikardi. Payda sisip oran duserdi. Veri gorunumlu bir
         uydurma uretmektense bastan baslamak dogru.
    """
    conn = None
    try:
        # Acilis da try icinde: bozulma ilk PRAGMA'da bile patlayabiliyor,
        # sqlite_master sorgusuna hic gelmeden.
        conn = _open_scratch(path)
        stale = [
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name IN ('tests','fails')"
            )
        ]
        if stale:
            print(
                f"  önceki çalıştırmadan kalan geçici tablolar silindi: "
                f"{', '.join(stale)}",
                file=sys.stderr,
            )
            for table in stale:
                conn.execute(f"DROP TABLE {table}")
    except sqlite3.DatabaseError:
        # DOSYA BOZUK.
        #
        # PRAGMA synchronous = OFF ile calisiyoruz (hiz icin; gecici bir
        # calisma alaninda dayanikliliga ihtiyac yok). Bedeli su: yazma
        # sirasinda islem kesilirse -- Ctrl+C, elektrik, disk dolmasi --
        # dosya yarim bir sayfayla kalabiliyor ve SQLite bir daha acamiyor:
        #
        #   sqlite3.DatabaseError: database disk image is malformed
        #
        # Kullaniciyi dosyayi elle silmeye zorlamak yanlis; icerigi zaten
        # tamamen atilacak gecici veri. Silip bastan aciyoruz.
        if path is None:
            raise
        if conn is not None:
            conn.close()
        print(
            f"  bozuk geçici veritabanı silindi ({path.name}) -- baştan başlanıyor",
            file=sys.stderr,
        )
        path.unlink(missing_ok=True)
        conn = _open_scratch(path)

    conn.execute(
        "CREATE TABLE tests (test_id INTEGER PRIMARY KEY, brand TEXT, model TEXT, age INTEGER)"
    )
    conn.execute("CREATE TABLE fails (test_id INTEGER, category TEXT, component TEXT)")
    return conn


def _open_scratch(path: Path | None) -> sqlite3.Connection:
    """
    Baglantiyi acar ve hiz ayarlarini uygular.

    PRAGMA PATLARSA BAGLANTI KAPATILIR. Bozuk bir dosyada ilk PRAGMA
    "database disk image is malformed" ile patliyor ve baglanti nesnesi hic
    DONMEDIGI icin cagiran taraf onu kapatamiyordu. Windows'ta acik bir
    SQLite tanitici dosyanin silinmesini engeller:

        PermissionError: [WinError 32] Dosya baska bir islem tarafindan
        kullanildigindan bu islem dosyaya erisemiyor

    Yani _scratch_db'nin "bozuk dosyayi sil, bastan basla" kurtarma yolu --
    kullaniciyi dosyayi elle silmekten kurtarmak icin yazilmis olan yol --
    tam da ihtiyac duyuldugu anda, tam da gelistirmenin yapildigi isletim
    sisteminde calismiyordu. Linux'ta acik dosya silinebildigi icin sorun
    orada gorunmuyordu.
    """
    conn = sqlite3.connect(str(path) if path else ":memory:")
    try:
        # Gecici calisma alani -- dayaniklilik gerekmiyor, hiz gerekiyor.
        conn.execute("PRAGMA journal_mode = OFF")
        conn.execute("PRAGMA synchronous = OFF")
        conn.execute("PRAGMA temp_store = MEMORY")
    except BaseException:
        conn.close()
        raise
    return conn


#: Ornekleme NOTU
#
# Ilk surumde ornekleme `test_id % N == 0` ile yapiliyordu. Gercek veride
# SIFIR test secti: DVSA'nin test_id degerleri bu varsayimi tasimiyor
# (ustelik eski `int(float(...))` cevrimi buyuk id'lerin son basamaklarini
# zaten bozuyordu -- bkz. _int).
#
# Artik NITELIKLI SATIR SAYACI kullaniliyor: tum filtrelerden gecen her
# N kayittan biri aliniyor. Bu, verinin id dagilimindan bagimsiz olarak
# her zaman ~1/N kayit verir.
#
# "Ilk N satiri al" YAPILMIYOR: dosya tarihe ya da bolgeye gore sirali
# olabilir ve bas taraf filoyu temsil etmeyebilir. Sayac her N'de bir
# aldigi icin kesit dosyanin tamamina yayilir.
#
# Red kalemleri tarafinda AYRI bir ornekleme karari YOK -- ve olmamali:
# ornekleme test_id kumesiyle tanimli, dolayisiyla `fails` tarafinda dogru
# davranis "tests'te olmayan test_id'yi hic yazmamak"tir. Bu, ayri bir
# sayac tutmadan hizali kalmayi saglar (bkz. load_failures).
#
# Onceden fails tablosuna DOSYADAKI HER eslesen kalem yaziliyordu. Sonuc
# dogruydu (build_stats INNER JOIN yapiyor) ama bedeli agirdi:
#   * --sample 10 yalnizca ilk gecisi hizlandiriyordu; ikinci gecis yine
#     tum test_item dosyasini (2023 icin 1,98 GB) yaziyordu.
#   * Gecici SQLite, ise yaramayacak on milyonlarca satirla sisiyordu --
#     ve `ix_fails_test` indeksi hepsinin uzerine kuruluyordu.


def load_tests(
    conn: sqlite3.Connection, path: Path, data_year: int, sample: int = 1
) -> int:
    """
    test_result dosyasindan hedef markalarin muayenelerini yukler.

    Yalnizca BASARISIZ ve BASARILI normal testler sayilir; tekrar testleri
    (retest) haric tutulur -- ayni arac ayni yil iki kez sayilirsa ariza
    orani yapay olarak sisirilir.

    Ayrica YALNIZCA binek arac sinifi (test_class_id = 4) ve TAMAMLANMIS
    muayeneler alinir; bkz. PASSENGER_CAR_TEST_CLASS ve COMPLETED_RESULTS.

    [sample] > 1 ise TUM FILTRELERDEN GECEN her `sample` kayittan biri
    alinir (bkz. yukaridaki ornekleme notu). Oranlar dogru kalir -- pay ve
    payda birlikte kuculur -- ama az sayida ornegi olan model/yas gruplari
    MIN_TESTS_PER_GROUP esigini gecemeyip elenir. Yani kapsam daralir,
    dogruluk daralmaz.
    """
    inserted = 0
    qualified = 0  # tum filtrelerden gecen kayit sayaci -- ornekleme buna bakar
    dropped_class = 0
    dropped_result = 0
    batch: list[tuple[int, str, str, int]] = []

    with open_table(path) as reader:
        _require(reader, {"test_id", "make", "model", "first_use_date", "test_result"}, path)
        has_type = "test_type" in (reader.fieldnames or [])
        has_class = "test_class_id" in (reader.fieldnames or [])
        if not has_class:
            # Sessizce devam etmek, motosiklet muayenelerinin otomobil
            # istatistigine karismasi demek. Durdurmuyoruz (eski bir kesit
            # dosyasi da islenebilmeli) ama yuksek sesle soyluyoruz.
            print(
                f"  UYARI: {path.name} içinde test_class_id sütunu yok -- "
                "motosiklet/kamyonet muayeneleri ayıklanamıyor.",
                file=sys.stderr,
            )

        for seen, row in enumerate(reader, 1):
            if has_type and (row.get("test_type") or "").strip().upper() not in ("NT", "N", ""):
                continue  # tekrar testi / yeniden inceleme -- sayma

            if has_class and (row.get("test_class_id") or "").strip() != PASSENGER_CAR_TEST_CLASS:
                dropped_class += 1
                continue  # motosiklet, otobus, yuk araci -- binek degil

            # Bos birakilmis sonuc "bilinmiyor" demek; ayiklamiyoruz ki
            # eksik bir sutun degeri sessizce filo kaybina yol acmasin.
            result = (row.get("test_result") or "").strip().upper()
            if result and result not in COMPLETED_RESULTS:
                dropped_result += 1
                continue  # terk edilmis / iptal / reddedilmis -- muayene yapilmadi

            brand = BRAND_MAP.get((row.get("make") or "").strip().upper())
            if brand is None:
                continue

            model = normalize_model(brand, row.get("model") or "")
            if not model:
                continue

            first_use = _year_of(row.get("first_use_date"))
            test_id = _int(row.get("test_id"))
            if first_use is None or test_id is None:
                continue

            age = data_year - first_use
            # 0 yas anlamsiz (yeni arac muayeneye girmez), 25+ kalan filo
            # temsili degil -- hayatta kalanlar zaten iyi bakilmis araclardir.
            if not (3 <= age <= 20):
                continue

            # Ornekleme EN SONDA: filtrelerden gecen kayitlar arasindan
            # her N'de biri. Filtreden once saysaydik, elenen satirlar
            # sayaci ilerletir ve secim seyrekleşirdi.
            qualified += 1
            if sample > 1 and qualified % sample:
                continue

            batch.append((test_id, brand, model, age))
            inserted += 1
            if len(batch) >= 50_000:
                conn.executemany("INSERT OR IGNORE INTO tests VALUES (?,?,?,?)", batch)
                batch.clear()
                print(f"  {seen:,} satır okundu, {inserted:,} test alındı...", file=sys.stderr)

    if batch:
        conn.executemany("INSERT OR IGNORE INTO tests VALUES (?,?,?,?)", batch)
    conn.commit()
    if dropped_class or dropped_result:
        print(
            f"  ayıklandı: {dropped_class:,} binek dışı araç, "
            f"{dropped_result:,} tamamlanmamış muayene",
            file=sys.stderr,
        )
    return inserted


def load_failures(
    conn: sqlite3.Connection,
    path: Path,
    item_categories: dict[int, tuple[IssueCategory, str]],
) -> int:
    """
    test_item dosyasindan red sebeplerini yukler.

    Yalnizca aracin muayeneden KALMASINA sebep olan kalemler sayilir;
    "advisory" (tavsiye) notlari sayilmaz -- tavsiye bir ariza degil,
    "bunu takip edin" uyarisidir ve orana katilirsa oran sisirilir.

    ONCE `load_tests` CAGRILMIS OLMALI: yalnizca `tests` tablosunda karsiligi
    olan test_id'ler yazilir. Boylece marka/yas/sinif filtrelerinden ve
    orneklemeden elenen muayenelerin kalemleri gecici veritabanina hic
    girmez. Sonucu degistirmez (build_stats zaten INNER JOIN yapiyordu),
    disk ve suresi degisir.
    """
    batch: list[tuple[int, str, str, int]] = []

    # `tests.test_id` INTEGER PRIMARY KEY, yani rowid -- EXISTS aramasi
    # ek indeks gerektirmez.
    insert_sql = (
        "INSERT INTO fails SELECT ?,?,? "
        "WHERE EXISTS (SELECT 1 FROM tests WHERE test_id = ?)"
    )
    if not conn.execute("SELECT 1 FROM tests LIMIT 1").fetchone():
        raise SystemExit(
            "load_failures, boş bir `tests` tablosuyla çağrıldı -- "
            "önce load_tests çalıştırılmalı. Aksi hâlde hiçbir red sebebi "
            "kaydedilmez ve arıza oranı sıfır çıkar."
        )

    with open_table(path) as reader:
        _require(reader, {"test_id", "rfr_id"}, path)
        # Sutun adi surumler arasinda degisiyor; ikisini de kabul ediyoruz.
        type_col = next(
            (c for c in ("rfr_type_code", "rfr_type") if c in (reader.fieldnames or [])),
            None,
        )

        for row in reader:
            if type_col:
                code = (row.get(type_col) or "").strip().upper()
                # A = advisory, P = pass/bilgi. Yalnizca kalma sebepleri:
                # F(ail), D(angerous), M(ajor).
                if code in ("A", "P"):
                    continue

            item_id = _int(row.get("rfr_id"))
            test_id = _int(row.get("test_id"))
            if item_id is None or test_id is None:
                continue
            mapped = item_categories.get(item_id)
            if mapped is None:
                continue

            category, component = mapped
            batch.append((test_id, category.value, component, test_id))
            if len(batch) >= 50_000:
                conn.executemany(insert_sql, batch)
                batch.clear()

    if batch:
        conn.executemany(insert_sql, batch)
    conn.commit()
    conn.execute("CREATE INDEX ix_fails_test ON fails(test_id)")
    # Sayimi tablodan okuyoruz: EXISTS suzgeci satirlarin bir kismini
    # yazmadigi icin "eslesen satir" sayaci gercekte kaydedileni vermez.
    inserted = conn.execute("SELECT COUNT(*) FROM fails").fetchone()[0]
    return inserted


def build_stats(conn: sqlite3.Connection, data_year: int) -> list[dict[str, Any]]:
    """SQLite icinde join + gruplama yapip yayinlanabilir kayitlari uretir."""
    cur = conn.cursor()

    # 1) Her (marka, model, yas) grubundaki toplam test sayisi -- payda.
    cur.execute(
        "SELECT brand, model, age, COUNT(*) FROM tests GROUP BY brand, model, age"
    )
    totals = {(b, m, a): n for b, m, a, n in cur.fetchall()}

    # 2) Her (marka, model, yas, kategori) icin BENZERSIZ kalan arac sayisi.
    #    DISTINCT kritik: bir arac ayni muayenede uc ayri fren kaleminden
    #    kalabilir; bunu 3 ariza saymak orani uce katlardi.
    cur.execute(
        """
        SELECT t.brand, t.model, t.age, f.category, COUNT(DISTINCT f.test_id)
        FROM fails f JOIN tests t ON t.test_id = f.test_id
        GROUP BY t.brand, t.model, t.age, f.category
        """
    )
    failures = {(b, m, a, c): n for b, m, a, c, n in cur.fetchall()}

    # 3) En sik gorulen bilesen adi -- kullaniciya "fren" yerine "fren diski"
    #    demek somut bir kontrol maddesine donusur.
    cur.execute(
        """
        SELECT t.brand, t.model, t.age, f.category, f.component, COUNT(*) AS n
        FROM fails f JOIN tests t ON t.test_id = f.test_id
        GROUP BY t.brand, t.model, t.age, f.category, f.component
        ORDER BY n DESC
        """
    )
    top_component: dict[tuple, str] = {}
    for brand, model, age, category, component, _n in cur.fetchall():
        top_component.setdefault((brand, model, age, category), component)

    # 4) Baseline: ayni yas + kategorideki ortalama ariza orani.
    #
    # DIKKAT -- baseline'in kapsami: yalnizca TR pazarinda satilan markalar
    # uzerinden hesaplanir, cunku digerleri okuma asamasinda zaten dusuruldu.
    # Yani "Ingiltere filo ortalamasi" degil, "Ingiltere'deki TR-pazari
    # markalari ortalamasi"dir. Bu markalar UK filosunun buyuk cogunlugunu
    # olusturdugu icin fark kucuktur, ama karsilastirmanin neye gore
    # yapildigini bilmek gerekir.
    age_totals: dict[int, int] = {}
    for (_b, _m, age), count in totals.items():
        age_totals[age] = age_totals.get(age, 0) + count

    age_failures: dict[tuple[int, str], int] = {}
    for (_b, _m, age, category), count in failures.items():
        age_failures[(age, category)] = age_failures.get((age, category), 0) + count

    baselines: dict[tuple[int, str], float] = {}
    for (age, category), failed in age_failures.items():
        total = age_totals.get(age, 0)
        if total >= MIN_TESTS_FOR_BASELINE:
            baselines[(age, category)] = failed / total

    stats: list[dict[str, Any]] = []
    for (brand, model, age, category), failed in failures.items():
        total = totals.get((brand, model, age), 0)
        if total < MIN_TESTS_PER_GROUP:
            continue  # az veriden oran uretme
        baseline = baselines.get((age, category))
        if baseline is None or baseline <= 0:
            continue  # baseline yoksa oran anlamsiz -- yayinlama

        rate = failed / total
        model_year = data_year - age
        stats.append(
            {
                "brand": brand,
                "model": model,
                "engine_code": None,  # MOT'ta motor kodu yok
                "year_from": model_year,
                "year_to": model_year,
                "category": category,
                "category_label": CATEGORY_LABELS_TR[IssueCategory(category)],
                "component_label": top_component.get((brand, model, age, category), ""),
                "vehicle_age_years": age,
                "test_count": total,
                "failure_count": failed,
                "failure_rate": round(rate, 4),
                "baseline_rate": round(baseline, 4),
                "relative_risk": round(rate / baseline, 2),
                "data_year": data_year,
                "source_type": "uk_mot",
                "source_note": SOURCE_NOTE,
            }
        )

    # Ortalamadan en cok sapanlar basta -- ilgi cekici olan bunlar.
    stats.sort(key=lambda s: (-s["relative_risk"], s["brand"], s["model"]))
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(
        description="UK MOT verisinden marka/model/yaş bazlı arıza oranı çıkarır."
    )
    parser.add_argument("--results", required=True, help="dft_test_result_YYYY.csv ya da .zip")
    parser.add_argument("--items", required=True, help="dft_test_item_YYYY.csv ya da .zip")
    parser.add_argument(
        "--lookup",
        required=True,
        help=(
            "lookup.zip ya da içinden çıkan dft_item_group_extract.csv. "
            "ZIP verilirse doğru tablo adına göre seçilir."
        ),
    )
    parser.add_argument("--data-year", type=int, required=True)
    parser.add_argument(
        "--scratch",
        default=None,
        help="geçici SQLite dosyası (verilmezse bellekte; büyük veride disk kullanın)",
    )
    parser.add_argument("--out", default=str(OUTPUT_FILE))
    parser.add_argument(
        "--sample",
        type=int,
        default=1,
        metavar="N",
        help=(
            "her N testten birini al (varsayılan 1 = tümü). --sample 10 "
            "işlemi ~10 kat hızlandırır; oranlar doğru kalır ama az örnekli "
            "model/yaş grupları eşiği geçemeyip elenir, yani kapsam daralır. "
            "Önce hızlı bir kesit görmek için kullanışlı."
        ),
    )
    args = parser.parse_args()

    if args.sample < 1:
        raise SystemExit("HATA: --sample en az 1 olmalı.")

    lookup_path = Path(args.lookup)
    print("Bileşen ağacı okunuyor...", file=sys.stderr)
    item_categories = load_item_categories(lookup_path)
    print(f"  {len(item_categories):,} bileşen eşlendi", file=sys.stderr)

    conn = _scratch_db(Path(args.scratch) if args.scratch else None)
    try:
        if args.sample > 1:
            # Ornekleme sessiz kalmamali: uretilen dosya tam veri sanilirsa
            # kapsam eksikligi "bu araca dair kayit yok" diye yorumlanir.
            print(
                f"ÖRNEKLEME AÇIK: her {args.sample} testten biri alınıyor. "
                "Oranlar geçerli, kapsam dar.",
                file=sys.stderr,
            )
        print("Muayene kayıtları okunuyor...", file=sys.stderr)
        tests = load_tests(conn, Path(args.results), args.data_year, args.sample)
        print(f"  {tests:,} test alındı", file=sys.stderr)

        print("Red sebepleri okunuyor...", file=sys.stderr)
        fails = load_failures(conn, Path(args.items), item_categories)
        print(f"  {fails:,} red sebebi alındı", file=sys.stderr)

        # SIFIR RED SEBEBI = SESSIZ ARIZA.
        #
        # Gercek bir calistirmada 3 milyon test yuklendi, ardindan
        # "0 red sebebi alindi" ve "0 istatistik kaydi uretildi" yazip
        # BASARIYLA cikildi. Bos bir mot_stats.json, "bu araclarda sorun
        # yok" gibi okunabilecek bir dosyadir -- olmamasi daha iyidir.
        if fails == 0:
            raise SystemExit(
                f"{tests:,} muayene yüklendi ama HİÇBİR red sebebi eşleşmedi.\n"
                "Bu, iki dosyanın birbirine bağlanamadığı anlamına gelir "
                "(test_id uzayları farklı olabilir ya da --items yanlış dosya).\n"
                "Boş bir istatistik dosyası yazmaktansa duruyoruz."
            )

        stats = build_stats(conn, args.data_year)
    finally:
        conn.close()

    out_path = Path(args.out)
    out_path.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"\n{len(stats):,} istatistik kaydı üretildi -> {out_path}\n"
        f"(en az {MIN_TESTS_PER_GROUP} test/grup, baseline için "
        f"{MIN_TESTS_FOR_BASELINE} test/yaş)\n"
        f"Sonraki adım: python -m seed.load_mot --file {out_path}"
    )


if __name__ == "__main__":
    main()
