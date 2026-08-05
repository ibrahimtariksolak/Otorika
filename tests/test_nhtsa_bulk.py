"""
NHTSA toplu dosya ayrıştırıcısı testleri -- veritabanı gerektirmez.

Bu testlerin en kritik olanı `test_personal_data_is_never_read`: toplu dosya
API'nin döndürmediği kişisel veriler (VIN, şehir, bayi telefonu, kullanıcı
adı) içerir. Bunların çıktıya sızmadığını test etmek, "dikkat ederiz"
demekten farklı olarak regresyonu yakalar.
"""
from pathlib import Path

import pytest

from seed.nhtsa_bulk import build_groups

# CMPL.txt (30 Nisan 2026) alan sırası. Testte okunabilir olsun diye
# yalnızca kullandığımız alanları isimlendiriyoruz.
_VIN = "1G1ZT51806F109149"
_CITY = "AUSTIN"
_DEALER_TEL = "5551234567"
_OPERATOR = "Ahmet Yilmaz"


def _row(
    make: str,
    model: str,
    year: int,
    component: str,
    description: str,
    *,
    crash: str = "N",
    fire: str = "N",
    injured: int = 0,
    deaths: int = 0,
    towed: str = "N",
    prod_type: str = "V",
) -> str:
    fields = [""] * 51
    fields[3] = make
    fields[4] = model
    fields[5] = str(year)
    fields[6] = crash
    fields[8] = fire
    fields[9] = str(injured)
    fields[10] = str(deaths)
    fields[11] = component
    # Kişisel veri alanları -- bilerek dolduruluyor ki sızarlarsa görelim.
    fields[12] = _CITY
    fields[14] = _VIN
    fields[19] = description
    fields[41] = _DEALER_TEL
    fields[45] = prod_type
    fields[48] = towed
    fields[50] = _OPERATOR
    return "\t".join(fields)


@pytest.fixture()
def bulk_file(tmp_path: Path) -> Path:
    rows = [
        # Toyota Corolla 1.8 / şanzıman -- 4 şikayet, 2'si çekiciyle götürülmüş
        *[
            _row("TOYOTA", "COROLLA 1.8", 2018, "POWER TRAIN",
                 f"Transmission slips {'x' * i}", towed="Y" if i < 2 else "N",
                 injured=1 if i == 0 else 0)
            for i in range(4)
        ],
        # Fiat Tipo -- Türkiye'de Egea; alias çalışmalı
        *[
            _row("FIAT", "TIPO 1.6", 2019, "ENGINE", f"Engine light {'y' * i}")
            for i in range(3)
        ],
        # ABD'de satılmayan marka -- düşmeli
        _row("RENAULT", "CLIO", 2018, "ENGINE", "Bu kayit dusmeli"),
        # Araç değil (lastik) -- düşmeli
        _row("TOYOTA", "COROLLA 1.8", 2018, "TIRES", "lastik", prod_type="T"),
        # Yıl aralığı dışında -- düşmeli
        _row("TOYOTA", "COROLLA 1.8", 2005, "POWER TRAIN", "cok eski"),
    ]
    path = tmp_path / "FLAT_CMPL.txt"
    path.write_text("\n".join(rows), encoding="utf-8")
    return path


def test_groups_by_brand_model_engine_component(bulk_file):
    groups = build_groups(bulk_file, 2012, 2024, None, min_complaints=3)

    keys = {(g["brand"], g["model"], g["engine_code"], g["component"]) for g in groups}
    assert ("Toyota", "COROLLA", "1.8", "POWER TRAIN") in keys
    assert ("Fiat", "Egea", "1.6", "ENGINE") in keys, (
        "Fiat Tipo, Türkiye'de Egea adıyla satılır; alias uygulanmalı."
    )


def test_brands_not_sold_in_us_are_dropped(bulk_file):
    """Renault ABD'de satılmıyor -- NHTSA hattı onu hiç üretmemeli."""
    groups = build_groups(bulk_file, 2012, 2024, None, min_complaints=1)
    assert all(g["brand"] != "Renault" for g in groups)


def test_non_vehicle_records_are_dropped(bulk_file):
    """Lastik/ekipman şikayeti kronik ARAÇ arızası değildir."""
    groups = build_groups(bulk_file, 2012, 2024, None, min_complaints=1)
    assert all(g["component"] != "TIRES" for g in groups)


def test_year_filter_excludes_out_of_range(bulk_file):
    groups = build_groups(bulk_file, 2012, 2024, None, min_complaints=1)
    assert all(2012 <= g["year_from"] and g["year_to"] <= 2024 for g in groups)


def test_min_complaints_threshold(bulk_file):
    """Eşiğin altındaki gruplar elenmeli -- tek şikayet kronik arıza değildir."""
    strict = build_groups(bulk_file, 2012, 2024, None, min_complaints=4)
    assert {g["component"] for g in strict} == {"POWER TRAIN"}


def test_severity_signals_are_captured(bulk_file):
    """Çekici ve yaralanma sayısı toplu dosyanın API'de olmayan artısı."""
    groups = build_groups(bulk_file, 2012, 2024, None, min_complaints=3)
    powertrain = next(g for g in groups if g["component"] == "POWER TRAIN")
    assert powertrain["towed_count"] == 2
    assert powertrain["injury_count"] == 1


def test_personal_data_is_never_read(bulk_file):
    """
    Toplu dosyadaki kişisel veri çıktıya SIZMAMALI.

    VIN, şehir, bayi telefonu ve kullanıcı adı; ayrıştırıcının hiç okumadığı
    alanlar. "Topladık ama kullanmadık" KVKK açısından savunulabilir bir
    konum değil -- veri hiç alınmamalı.
    """
    groups = build_groups(bulk_file, 2012, 2024, None, min_complaints=1)
    blob = repr(groups)
    for leaked in (_VIN, _CITY, _DEALER_TEL, _OPERATOR):
        assert leaked not in blob, f"kişisel veri sızdı: {leaked}"


def test_brand_filter(bulk_file):
    groups = build_groups(bulk_file, 2012, 2024, {"Fiat"}, min_complaints=1)
    assert {g["brand"] for g in groups} == {"Fiat"}
