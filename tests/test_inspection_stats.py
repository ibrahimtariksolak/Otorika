"""
InspectionStat modeli ve MOT yükleyici testleri -- veritabanı gerektirir.

Yükleyicinin idempotent olması bu hatta özel olarak önemli: DVSA verisini
yıllık yayımlıyor ve zaman zaman revize ediyor. Script'i iki kez çalıştırmak
(ya da revize dosyayı yeniden yüklemek) veriyi ikiye katlarsa, tüm oranlar
sessizce bozulur.
"""
import json

import pytest
from sqlalchemy import select

from app.models.inspection_stat import InspectionSourceType, InspectionStat

_SOURCE_NOTE = (
    "Kaynak: DVSA MOT Anonymised Data. Open Government Licence v3.0 — "
    "© Crown copyright."
)


def _record(brand="Peugeot", model="308", category="brakes", age=8,
            rate=0.30, baseline=0.18, data_year=2024, tests=400):
    return {
        "brand": brand,
        "model": model,
        "engine_code": None,
        "year_from": data_year - age,
        "year_to": data_year - age,
        "category": category,
        "component_label": "Brake discs",
        "vehicle_age_years": age,
        "test_count": tests,
        "failure_count": int(tests * rate),
        "failure_rate": rate,
        "baseline_rate": baseline,
        "data_year": data_year,
        "source_type": "uk_mot",
        "source_note": _SOURCE_NOTE,
    }


# --------------------------------------------------------------------------
# Model davranışı -- veritabanı gerektirmez
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "rate,baseline,expected",
    [
        (0.30, 0.15, 2.0),   # ortalamanın iki katı
        (0.15, 0.15, 1.0),   # ortalama
        (0.05, 0.20, 0.25),  # ortalamanın çok altında
    ],
)
def test_relative_risk(rate, baseline, expected):
    stat = InspectionStat(failure_rate=rate, baseline_rate=baseline)
    assert stat.relative_risk == pytest.approx(expected)


def test_relative_risk_without_baseline_is_neutral():
    """
    Baseline 0 ise oran bölünemez. 1.0 (nötr) dönmek, sonsuz ya da çökme
    yerine "karşılaştıracak veri yok" demenin en zararsız yolu.
    """
    stat = InspectionStat(failure_rate=0.3, baseline_rate=0)
    assert stat.relative_risk == 1.0


def test_small_samples_are_not_statistically_usable():
    """
    30 testin altında tek aracın arızası oranı %3'ten fazla oynatır.
    Böyle bir oranı yayınlamak, veri görünümlü bir uydurmadır.
    """
    assert not InspectionStat(test_count=12).is_statistically_usable
    assert InspectionStat(test_count=400).is_statistically_usable


# --------------------------------------------------------------------------
# Yükleyici -- veritabanı gerektirir
# --------------------------------------------------------------------------


@pytest.fixture()
def load_into(db_session, tmp_path, monkeypatch):
    """`seed.load_mot.load`'u test oturumuna bağlayan yardımcı."""
    import seed.load_mot as load_mot

    class _SessionProxy:
        def __enter__(self):
            return db_session

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(load_mot, "SessionLocal", _SessionProxy)
    # Test transaction'ı sonunda rollback edilecek; commit'i no-op yap.
    monkeypatch.setattr(db_session, "commit", db_session.flush)

    def _run(records, replace_year=None):
        path = tmp_path / "mot_stats.json"
        path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
        return load_mot.load(path, replace_year)

    return _run


def _count(db_session, **filters) -> int:
    stmt = select(InspectionStat)
    for key, value in filters.items():
        stmt = stmt.where(getattr(InspectionStat, key) == value)
    return len(db_session.execute(stmt).scalars().all())


def test_load_creates_records(db_session, load_into):
    created, updated = load_into([_record(), _record(category="suspension", rate=0.10)])
    assert (created, updated) == (2, 0)
    assert _count(db_session, brand="Peugeot") == 2


def test_load_is_idempotent(db_session, load_into):
    """
    Aynı dosyayı iki kez yüklemek veriyi İKİYE KATLAMAMALI.

    Veri hatları en çok tekrar çalıştırmadan bozulur; bu test tam olarak
    o senaryoyu tutar.
    """
    records = [_record()]
    load_into(records)
    created, updated = load_into(records)

    assert (created, updated) == (0, 1)
    assert _count(db_session, brand="Peugeot", category="brakes") == 1


def test_reload_updates_values(db_session, load_into):
    """Revize edilmiş dosya yeniden yüklendiğinde oran güncellenmeli."""
    load_into([_record(rate=0.30)])
    load_into([_record(rate=0.22)])

    stat = db_session.execute(
        select(InspectionStat).where(InspectionStat.brand == "Peugeot")
    ).scalar_one()
    assert float(stat.failure_rate) == pytest.approx(0.22)


def test_replace_year_clears_previous_data(db_session, load_into):
    load_into([_record(model="308"), _record(model="208")])
    created, _ = load_into([_record(model="308")], replace_year=2024)

    assert created == 1
    assert _count(db_session, data_year=2024) == 1, (
        "--replace-year, o yıla ait eski kayıtları temizlemeli."
    )


def test_attribution_is_stored_with_every_record(db_session, load_into):
    """
    OGL v3.0 atfı ZORUNLU kılıyor. Atıf kayıtla birlikte saklanmazsa,
    veri dışarı aktarıldığında lisans şartı ihlal edilir.
    """
    load_into([_record()])
    stat = db_session.execute(select(InspectionStat)).scalar_one()
    assert "Open Government Licence" in stat.source_note
    assert stat.source_type is InspectionSourceType.UK_MOT
