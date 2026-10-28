"""
Muayene istatistiklerinin rapora bağlanması.

NEDEN BU TESTLER VAR

`inspection_stats` tablosu, migration'ı ve veri hattı vardı ama HİÇBİR KOD
OKUMUYORDU. Tablo dolabiliyor, kimse göremiyordu. Okuma yolu eklenirken en
kritik iki risk şu:

  1. Ölçülmemiş bir şeyi ölçülmüş gibi sunmak. MOT motora ve şanzımana
     bakmaz; raporda o satırların olmaması "sorun yok" sanılır.
  2. Baseline'sız oran yayınlamak. "%18 fren arızası" tek başına anlamsız --
     ortalama %12 ise kötü, %25 ise iyidir.

Puanlama sistemini tam da bu yüzden kaldırmıştık: paydası olmayan bir payı
ölçüm diye sunuyordu.
"""
import uuid

import pytest

from app.models.inspection_stat import InspectionSourceType, InspectionStat
from app.services.inspection_stat_service import (
    MIN_RELATIVE_RISK,
    MIN_TEST_COUNT,
    MOT_UNCOVERED_CATEGORIES,
    attribution_notes,
    find_inspection_stats,
    uncovered_category_labels,
)
from app.services.issue_category import IssueCategory

_SOURCE = (
    "Contains public sector information licensed under the Open Government "
    "Licence v3.0. Kaynak: DVSA MOT testing data."
)


def _add_stat(
    db,
    *,
    brand,
    model="Clio",
    category="brakes",
    component_label="Fren diski",
    age=8,
    test_count=1000,
    failure_rate=0.18,
    baseline_rate=0.10,
    data_year=2024,
    source_note=_SOURCE,
):
    stat = InspectionStat(
        brand=brand,
        model=model,
        engine_code=None,
        year_from=None,
        year_to=None,
        category=category,
        component_label=component_label,
        vehicle_age_years=age,
        test_count=test_count,
        failure_count=int(test_count * failure_rate),
        failure_rate=failure_rate,
        baseline_rate=baseline_rate,
        source_type=InspectionSourceType.UK_MOT,
        source_note=source_note,
        data_year=data_year,
    )
    db.add(stat)
    db.flush()
    return stat


@pytest.fixture()
def brand(db_session):
    return f"Marka{uuid.uuid4().hex[:6]}"


def test_stats_are_returned_for_vehicle(db_session, brand):
    _add_stat(db_session, brand=brand)
    results = find_inspection_stats(db_session, brand=brand, model="Clio")
    assert len(results) == 1
    assert results[0].component_label == "Fren diski"


def test_below_average_results_are_hidden(db_session, brand):
    """
    Ortalamanın ALTINDA kalan sistem "sorun" değildir, gösterilmez.

    Kullanıcıya yalnızca dikkat etmesi gereken sistemleri söylüyoruz;
    ortalama bir sonucu uyarı gibi sunmak gürültü üretir.
    """
    _add_stat(db_session, brand=brand, failure_rate=0.08, baseline_rate=0.10)
    assert find_inspection_stats(db_session, brand=brand, model="Clio") == []


def test_marginal_difference_is_not_a_signal(db_session, brand):
    """
    Ortalamaya çok yakın fark sinyal değil gürültüdür.

    %10,5'e karşı %10'u "riskli" diye sunmak, istatistiksel olarak ayırt
    edilemeyen bir farkı uyarıya dönüştürmek olurdu.
    """
    _add_stat(db_session, brand=brand, failure_rate=0.105, baseline_rate=0.10)
    assert find_inspection_stats(db_session, brand=brand, model="Clio") == []
    assert MIN_RELATIVE_RISK > 1.0


def test_thin_samples_are_excluded(db_session, brand):
    """
    Az test üzerinden hesaplanan oran yayınlanmaz.

    30 testin altında tek bir aracın arızası oranı %3'ten fazla oynatır.
    Böyle bir oranı "bu model fren yapmıyor" diye sunmak, veri görünümlü
    bir uydurmadır.
    """
    _add_stat(db_session, brand=brand, test_count=MIN_TEST_COUNT - 1)
    assert find_inspection_stats(db_session, brand=brand, model="Clio") == []


def test_closest_age_group_is_chosen(db_session, brand):
    """
    Arıza oranı yaşla çok güçlü değişir (8 yaşında %8, 15 yaşında %30).

    Kullanıcının aracını farklı yaştaki bir grupla kıyaslamak, yaşlanmayı
    marka kusuru gibi gösterirdi.
    """
    _add_stat(db_session, brand=brand, age=3, failure_rate=0.14, baseline_rate=0.10)
    _add_stat(db_session, brand=brand, age=12, failure_rate=0.40, baseline_rate=0.10)

    # 2022 model -> yaklasik 3-4 yasinda
    results = find_inspection_stats(db_session, brand=brand, model="Clio", year=2022)
    assert len(results) == 1
    assert results[0].vehicle_age_years == 3, (
        "kullanıcının aracının yaşına en yakın grup seçilmeli"
    )


def test_one_row_per_category(db_session, brand):
    """Aynı kategori altı farklı yaş için altı kez listelenmemeli."""
    for age in (5, 8, 11, 14):
        _add_stat(db_session, brand=brand, age=age, failure_rate=0.30, baseline_rate=0.10)
    results = find_inspection_stats(db_session, brand=brand, model="Clio", year=2016)
    assert len(results) == 1


def test_riskiest_category_comes_first(db_session, brand):
    _add_stat(db_session, brand=brand, category="brakes",
              component_label="Fren", failure_rate=0.15, baseline_rate=0.10)
    _add_stat(db_session, brand=brand, category="suspension",
              component_label="Süspansiyon", failure_rate=0.40, baseline_rate=0.10)

    results = find_inspection_stats(db_session, brand=brand, model="Clio")
    assert [r.component_label for r in results] == ["Süspansiyon", "Fren"]


def test_relative_risk_uses_baseline(db_session, brand):
    """Gösterilen sayı mutlak oran değil, ortalamaya göre konum olmalı."""
    stat = _add_stat(db_session, brand=brand, failure_rate=0.18, baseline_rate=0.09)
    assert stat.relative_risk == pytest.approx(2.0)


# --------------------------------------------------------------------------
# Lisans ve kapsam dürüstlüğü
# --------------------------------------------------------------------------


def test_attribution_travels_with_data(db_session, brand):
    """
    OGL v3.0 atfı ZORUNLU kılar. Veri gösteriliyorsa atıf da gösterilmeli.
    """
    _add_stat(db_session, brand=brand)
    stats = find_inspection_stats(db_session, brand=brand, model="Clio")
    notes = attribution_notes(stats)
    assert len(notes) == 1
    assert "Open Government Licence" in notes[0]


def test_attribution_is_deduplicated(db_session, brand):
    """Altı kartın altına aynı lisans metnini altı kez basmak okunmaz."""
    _add_stat(db_session, brand=brand, category="brakes", failure_rate=0.3)
    _add_stat(db_session, brand=brand, category="suspension", failure_rate=0.3)
    stats = find_inspection_stats(db_session, brand=brand, model="Clio")
    assert len(stats) == 2
    assert len(attribution_notes(stats)) == 1


def test_engine_and_transmission_are_declared_unmeasured():
    """
    MOT motorun ve şanzımanın İÇİNE BAKMAZ.

    Bu söylenmezse kullanıcı raporda motor satırı görmeyince "motorda sorun
    yok" sanar. Oysa ölçülmemiş. Ölçülmemiş bir şeyi ölçülmüş gibi sunmak,
    bu projede tekrar tekrar düzelttiğimiz hata.
    """
    assert IssueCategory.ENGINE in MOT_UNCOVERED_CATEGORIES
    assert IssueCategory.TRANSMISSION in MOT_UNCOVERED_CATEGORIES

    labels = uncovered_category_labels()
    assert len(labels) == len(MOT_UNCOVERED_CATEGORIES)
    assert all(isinstance(label, str) and label for label in labels)


# --------------------------------------------------------------------------
# Rapora bağlanma
# --------------------------------------------------------------------------


def test_report_includes_inspection_stats(db_session, brand):
    """
    Asıl amaç: kronik arıza kaydı OLMAYAN araçta bile rapor bilgi versin.

    Renault, Peugeot, Citroën, Dacia, Škoda, Seat, Opel ABD'de satılmadığı
    için NHTSA'da hiç kayıtları yok. Türkiye'nin en çok sürdüğü arabalarda
    tek veri kaynağımız bu.
    """
    from app.services.vehicle_report_service import build_report

    _add_stat(db_session, brand=brand, failure_rate=0.25, baseline_rate=0.10)
    report = build_report(db_session, brand=brand, model="Clio")

    assert report.issue_count == 0, "bu araçta kronik arıza kaydı yok"
    assert len(report.inspection_stats) == 1, (
        "kronik arıza kaydı olmayan araçta muayene verisi gösterilmeli"
    )
    assert report.inspection_sources, "atıf taşınmalı"
    assert report.inspection_uncovered, "kapsam uyarısı taşınmalı"


def test_report_omits_license_text_when_no_data(db_session, brand):
    """
    Veri yokken lisans metni basmak, olmayan bir kaynağa atıf yapmaktır.

    Aynı şekilde "bu veri motoru kapsamaz" demek de anlamsız: ortada
    kapsanan bir şey yok.
    """
    from app.services.vehicle_report_service import build_report

    report = build_report(db_session, brand=brand, model="Clio")
    assert report.inspection_stats == []
    assert report.inspection_sources == []
    assert report.inspection_uncovered == []
    assert report.inspection_data_available is False


def test_data_without_signal_is_not_reported_as_no_data(db_session, brand):
    """
    Veri VAR ama hiçbir sistem ortalamanın belirgin üstünde değil.

    Bu durumda `inspection_stats` yine boş -- ama "veri yok" DEĞİL. İkisini
    ayırt etmeyen bir rapor ya ölçülmüş bir iyi haberi saklar ya da
    olmayan veriyi "sorun görünmüyor" diye sunar.
    """
    from app.services.vehicle_report_service import build_report

    _add_stat(db_session, brand=brand, failure_rate=0.09, baseline_rate=0.10)
    report = build_report(db_session, brand=brand, model="Clio")

    assert report.inspection_stats == []
    assert report.inspection_data_available is True
    # "Sorun görünmüyor" da veriye dayanan bir ifade: atıf ve kapsam
    # uyarısı (motor/şanzıman ölçülmez) onunla birlikte gitmeli.
    assert report.inspection_sources, "OGL atfı veri kullanıldığı için şart"
    assert report.inspection_uncovered, "kapsam uyarısı olmadan 'sorun yok' motoru da kapsıyor sanılır"


def test_thin_data_does_not_count_as_available(db_session, brand):
    """30 testin altı yayınlanmadığı gibi "veri var" da sayılmaz."""
    from app.services.vehicle_report_service import build_report

    _add_stat(db_session, brand=brand, test_count=MIN_TEST_COUNT - 1)
    report = build_report(db_session, brand=brand, model="Clio")

    assert report.inspection_data_available is False


# --------------------------------------------------------------------------
# Eksik migration raporu DUSURMEMELI
# --------------------------------------------------------------------------
#
# Gercek kurulumda `alembic upgrade head` calistirilmamisti ve satin alma
# oncesi rapor komple "Sunucuda hata oluştu" veriyordu. Sebep: rapor
# inspection_stats tablosunu sorguluyor, tablo yok, ProgrammingError 500'e
# donusuyor.
#
# Muayene istatistikleri raporun TAMAMLAYICI parcasi; cekirdek deger kronik
# ariza kayitlarinda. Eksik bir yan tablo yuzunden calisabilecek bir urunu
# tamamen kapatmak yanlis.


def test_report_survives_missing_inspection_table(db_session, brand, caplog):
    """
    Tablo yoksa rapor CALISMAYA DEVAM ETMELI, 500 vermemeli.

    Sessizce yutmuyoruz: günlüğe net bir uyarı yazılır.
    """
    import logging

    from sqlalchemy import text

    from app.services.vehicle_report_service import build_report

    db_session.execute(text("DROP TABLE IF EXISTS inspection_stats CASCADE"))
    db_session.flush()

    with caplog.at_level(logging.WARNING):
        report = build_report(db_session, brand=brand, model="Clio")

    assert report.inspection_stats == []
    assert any("alembic upgrade head" in r.message for r in caplog.records), (
        "eksik migration günlüğe yazılmalı -- sessiz yutma değil"
    )


def test_real_query_errors_still_raise(db_session, brand, monkeypatch):
    """
    'Tablo yok' DISINDAKI hatalar yutulmamali.

    Her ProgrammingError'i yakalasaydik, yazim hatasi olan bir sorgu da
    sessizce "veri yok" diye gorunurdu -- bulunmasi en zor hata turu.
    """
    import app.services.inspection_stat_service as svc

    monkeypatch.setattr(svc, "_is_missing_table", lambda exc: False)
    db_session.execute(__import__("sqlalchemy").text(
        "DROP TABLE IF EXISTS inspection_stats CASCADE"))
    db_session.flush()

    with pytest.raises(Exception):
        svc.find_inspection_stats(db_session, brand=brand, model="Clio")
