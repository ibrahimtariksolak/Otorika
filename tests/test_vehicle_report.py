"""
Satın alma öncesi rapor ve arıza kategorilendirme testleri.

Bu iki bileşenin testi özellikle önemli çünkü rapor deterministik --
yani "aynı girdi hep aynı çıktıyı verir" iddiası test edilebilir bir
iddiadır ve regresyonu testle yakalanabilir. LLM'e bağlansaydı bu
mümkün olmayacaktı.
"""
import json
import uuid

import pytest

from app.models.chronic_issue import (
    ChronicIssue,
    ChronicIssueConfidence,
    ChronicIssueSourceType,
)
from app.services.issue_category import IssueCategory, categorize
from app.services.vehicle_report_service import build_report


# --------------------------------------------------------------------------
# Kategorilendirme -- veritabanı gerektirmez
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "title,symptom,cause,expected",
    [
        (
            "Şanzıman kontrol ünitesi yazılım sorunları",
            "Vites geçişlerinde sarsıntı",
            "ZF 8 ileri otomatik şanzımanın yazılım kalibrasyonu",
            IssueCategory.TRANSMISSION,
        ),
        (
            "Triger kayışı erken aşınma uyarısı",
            "Motordan tıkırtı",
            "Kayış malzemesi turbo ısısıyla sertleşiyor",
            IssueCategory.ENGINE,
        ),
        (
            "DPF ve EGR valfi tıkanıklığı",
            "Güç kaybı ve arıza lambası",
            "Kısa mesafe kullanımında rejenerasyon tamamlanmıyor",
            IssueCategory.FUEL,
        ),
        (
            "Elektrikli park freni arızası",
            "Fren uyarı lambası yanıyor",
            "Aktüatör motoru sıkışıyor",
            IssueCategory.BRAKES,
        ),
        (
            "Amortisör ve salıncak burcu aşınması",
            "Bozuk yolda tıkırtı",
            "Burçlar erken yorulur",
            IssueCategory.SUSPENSION,
        ),
        (
            "Karoser paslanması",
            "Kapı altlarında pas",
            "Boya kalınlığı yetersiz",
            IssueCategory.BODY,
        ),
    ],
)
def test_categorize_from_turkish_text(title, symptom, cause, expected):
    assert categorize(title, symptom, cause) is expected


def test_categorize_prefers_nhtsa_component_over_text():
    """
    NHTSA kaydında kaynağın kendi sınıflandırması metinden önce gelir.
    Metinde "motor" geçse bile bileşen POWER TRAIN ise şanzıman sayılır.
    """
    category = categorize(
        title="Motor ve aktarma organı şikayeti",
        symptom="Motordan ses",
        probable_cause="",
        source_note="NHTSA (ABD) şikayet veritabanı: 9 şikayet, bileşen 'POWER TRAIN'.",
    )
    assert category is IssueCategory.TRANSMISSION


def test_categorize_returns_other_for_unrecognized_text():
    assert categorize("Anlamsız bir kayıt", "xyz", "abc") is IssueCategory.OTHER


def test_categorize_is_deterministic():
    """Aynı girdi her çağrıda aynı sonucu vermeli -- raporun temel iddiası."""
    args = ("DPF tıkanıklığı", "Güç kaybı", "Rejenerasyon tamamlanmıyor", None)
    results = {categorize(*args) for _ in range(20)}
    assert len(results) == 1


# --------------------------------------------------------------------------
# Rapor -- veritabanı gerektirir
# --------------------------------------------------------------------------


def _add_issue(
    db,
    *,
    brand="Peugeot",
    model="308",
    engine_code="1.2 PureTech",
    title="Zincir gerdirici sesi",
    symptom="Soğukta motordan tıkırtı",
    probable_cause="Gerdirici baskı yapmıyor",
    confidence=ChronicIssueConfidence.HIGH,
    verification_count=20,
    year_from=2014,
    year_to=2020,
    cost=(8000, 25000),
):
    issue = ChronicIssue(
        brand=brand,
        model=model,
        engine_code=engine_code,
        year_from=year_from,
        year_to=year_to,
        title=title,
        symptom=symptom,
        probable_cause=probable_cause,
        estimated_cost_min_try=cost[0],
        estimated_cost_max_try=cost[1],
        source_type=ChronicIssueSourceType.EDITORIAL,
        source_note="Test kaydı",
        confidence=confidence,
        verification_count=verification_count,
    )
    db.add(issue)
    db.flush()
    return issue


def test_report_with_no_matching_issues_is_empty(db_session):
    """
    Kayıt yoksa rapor BOŞ döner ama kontrol listesi ve sorular yine gelir.

    Not: eskiden burada `overall_score == 100` iddiası vardı. Puanlama
    kaldırıldı çünkü şikayet sayısı bir kesirin yalnızca payıydı --
    payda (yoldaki araç sayısı) bilinmeden skor, güvenilirliği değil
    satış hacmini ölçüyordu.
    """
    report = build_report(
        db_session, brand=f"Marka{uuid.uuid4().hex[:6]}", model="Model", engine_code=None
    )
    assert report.known_issues == []
    assert report.issue_count == 0
    assert report.category_summaries == []
    # Kayıt yokken bile genel kontrol maddeleri ve sorular dönmeli.
    assert len(report.seller_questions) >= 2
    assert any("OBD" in item for item in report.inspection_checklist)


def test_report_counts_issues_per_category(db_session):
    """Kategori özeti PUAN değil SAYI taşır."""
    brand = f"Marka{uuid.uuid4().hex[:6]}"
    _add_issue(db_session, brand=brand)

    report = build_report(
        db_session, brand=brand, model="308", engine_code="1.2 PureTech", year=2018
    )

    assert len(report.known_issues) == 1
    engine = next(
        c for c in report.category_summaries if c.category is IssueCategory.ENGINE
    )
    assert engine.issue_count == 1
    assert not hasattr(engine, "score"), "kategori özeti puan taşımamalı"


def test_categories_without_records_are_absent(db_session):
    """
    Kaydı olmayan kategori listede HİÇ görünmez.

    Eskiden "kayıt yok" satırı olarak görünüyordu; gösterilecek bir puan
    kalmayınca bu satırlar yalnızca gürültü.
    """
    brand = f"Marka{uuid.uuid4().hex[:6]}"
    _add_issue(db_session, brand=brand)

    report = build_report(db_session, brand=brand, model="308")
    categories = {c.category for c in report.category_summaries}
    assert IssueCategory.ELECTRICAL not in categories


def test_safety_critical_categories_are_flagged(db_session):
    """
    Fren ve süspansiyon ayrıca işaretlenir: bu sistemlerdeki bir arıza
    yolda kalma değil KAZA riskidir ve sayıdan bağımsız olarak
    kullanıcıya bildirilmelidir.
    """
    brand = f"Marka{uuid.uuid4().hex[:6]}"
    _add_issue(
        db_session,
        brand=brand,
        title="Fren diski titreşimi",
        symptom="Frene basınca direksiyon titriyor",
        probable_cause="Disk yüzeyi düzensiz aşınıyor",
    )

    report = build_report(db_session, brand=brand, model="308")
    brakes = next(
        c for c in report.category_summaries if c.category is IssueCategory.BRAKES
    )
    assert brakes.safety_critical
    assert report.safety_critical_count == 1


def test_engine_unspecified_records_are_counted_separately(db_session):
    """
    Motoru belirtilmemiş kayıtlar AYRI sayılır.

    NHTSA verisinin %77'sinde motor kodu yok ve bunlar sorguda "her
    motora uyar" sayılıyor. Kullanıcı hangi motoru seçerse seçsin aynı
    kayıtları görüyordu; bunları "senin motorunun sorunu" gibi sunmak
    yanıltıcı olur.
    """
    brand = f"Marka{uuid.uuid4().hex[:6]}"
    _add_issue(db_session, brand=brand, engine_code="1.2 PureTech", title="Motora özel")
    _add_issue(db_session, brand=brand, engine_code=None, title="Model geneli")

    report = build_report(
        db_session, brand=brand, model="308", engine_code="1.2 PureTech"
    )
    assert report.issue_count == 2
    assert report.engine_specific_count == 1
    assert report.model_wide_count == 1


def test_report_year_filter_excludes_out_of_range_issues(db_session):
    brand = f"Marka{uuid.uuid4().hex[:6]}"
    _add_issue(db_session, brand=brand, year_from=2014, year_to=2018)

    inside = build_report(db_session, brand=brand, model="308", year=2016)
    outside = build_report(db_session, brand=brand, model="308", year=2023)

    assert len(inside.known_issues) == 1
    assert len(outside.known_issues) == 0


def test_report_seller_questions_reference_actual_issue(db_session):
    """Sorular uydurulmuş değil, gerçek kayıttan türetilmiş olmalı."""
    brand = f"Marka{uuid.uuid4().hex[:6]}"
    _add_issue(db_session, brand=brand, title="Zincir gerdirici sesi")

    report = build_report(db_session, brand=brand, model="308")

    assert any("Zincir gerdirici sesi" in q for q in report.seller_questions)


def test_report_is_deterministic(db_session):
    brand = f"Marka{uuid.uuid4().hex[:6]}"
    _add_issue(db_session, brand=brand)

    first = build_report(db_session, brand=brand, model="308", year=2018, mileage_km=120_000)
    second = build_report(db_session, brand=brand, model="308", year=2018, mileage_km=120_000)

    assert first.issue_count == second.issue_count
    assert [c.issue_count for c in first.category_summaries] == [
        c.issue_count for c in second.category_summaries
    ]
    assert first.seller_questions == second.seller_questions
    assert first.inspection_checklist == second.inspection_checklist


def test_report_endpoint_requires_no_auth(client):
    """Rapor uç noktası kronik arıza araması gibi herkese açık olmalı."""
    resp = client.get(
        "/api/v1/vehicle-report",
        params={"brand": f"Marka{uuid.uuid4().hex[:6]}", "model": "Model"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["issue_count"] == 0
    assert body["category_summaries"] == []
    assert "overall_score" not in body, "puan alanı kaldırıldı"
    assert "verdict" not in body, "hüküm alanı kaldırıldı"
    assert "seller_questions" in body


def test_report_endpoint_rejects_missing_brand(client):
    resp = client.get("/api/v1/vehicle-report", params={"model": "308"})
    assert resp.status_code == 422, resp.text


# --------------------------------------------------------------------------
# Arama sonucu sınırı
# --------------------------------------------------------------------------
#
# NHTSA hattından sonra tek bir marka 1.400'den fazla kayıt taşıyabiliyor.
# Limitsiz arama hem yanıtı şişirir hem mobil tarafta tüm sonuçları tek
# listede çizerken donmaya yol açar.


def test_search_respects_limit(db_session):
    from app.services.chronic_issue_service import search_by_vehicle

    brand = f"Marka{uuid.uuid4().hex[:6]}"
    for index in range(8):
        _add_issue(db_session, brand=brand, title=f"Arıza {index}", verification_count=index)

    results = search_by_vehicle(db_session, brand=brand, model="308", limit=3)
    assert len(results) == 3


def test_search_orders_by_verification_count(db_session):
    """
    Sıralama olmadan hangi kayıtların döneceği veritabanının insafına
    kalıyordu. En çok doğrulanmış kayıt en üstte olmalı.
    """
    from app.services.chronic_issue_service import search_by_vehicle

    brand = f"Marka{uuid.uuid4().hex[:6]}"
    _add_issue(db_session, brand=brand, title="Az doğrulanmış", verification_count=2)
    _add_issue(db_session, brand=brand, title="Çok doğrulanmış", verification_count=90)

    results = search_by_vehicle(db_session, brand=brand, model="308")
    assert results[0].title == "Çok doğrulanmış"


def test_search_limit_is_capped(db_session):
    """Aşırı büyük limit istekleri üst sınıra çekilmeli."""
    from app.services.chronic_issue_service import MAX_SEARCH_LIMIT, search_by_vehicle

    brand = f"Marka{uuid.uuid4().hex[:6]}"
    _add_issue(db_session, brand=brand)
    results = search_by_vehicle(db_session, brand=brand, model="308", limit=10_000)
    assert len(results) <= MAX_SEARCH_LIMIT


# --------------------------------------------------------------------------
# "undefined" tuzağı
# --------------------------------------------------------------------------
#
# `new URLSearchParams({ x: undefined })` sessizce `x=undefined` üretir;
# JavaScript'in "değer yok" ifadesi sunucuya "undefined" ADLI bir değer
# olarak gelir. Gerçek kullanımda bu, motor kodu opsiyonel olduğu hâlde
# boş bırakıldığında SIFIR sonuç döndürüyordu -- "opsiyonel" alanı boş
# bırakmak aramayı genişletmek yerine imkânsız hâle getiriyordu.


@pytest.mark.parametrize("emptyish", ["", "  ", "undefined", "null", "NULL", "None"])
def test_search_ignores_emptyish_engine_code(db_session, emptyish):
    """Anlamsız motor kodu FİLTRE SAYILMAMALI, aramayı boşa düşürmemeli."""
    from app.services.chronic_issue_service import search_by_vehicle

    brand = f"Marka{uuid.uuid4().hex[:6]}"
    _add_issue(db_session, brand=brand, engine_code="1.0 TSI")

    results = search_by_vehicle(
        db_session, brand=brand, model="308", engine_code=emptyish
    )
    assert len(results) == 1, (
        f"{emptyish!r} motor kodu sanılıp sonuç elendi -- opsiyonel alan "
        "boş bırakılınca arama GENİŞLEMELİ."
    )


def test_search_without_engine_returns_superset(db_session):
    """
    Motor kodu verilmeyen arama, verilen aramanın ÜST KÜMESİ olmalı.
    "Opsiyonel" kelimesinin anlamı budur.
    """
    from app.services.chronic_issue_service import search_by_vehicle

    brand = f"Marka{uuid.uuid4().hex[:6]}"
    _add_issue(db_session, brand=brand, engine_code="1.0 TSI", title="TSI arızası")
    _add_issue(db_session, brand=brand, engine_code="1.6 TDI", title="TDI arızası")

    with_engine = search_by_vehicle(db_session, brand=brand, model="308", engine_code="1.0 TSI")
    without = search_by_vehicle(db_session, brand=brand, model="308")

    assert len(with_engine) == 1
    assert len(without) == 2
    assert {i.id for i in with_engine} <= {i.id for i in without}


# --------------------------------------------------------------------------
# Motor filtresi kayıt GİZLEMEMELİ
# --------------------------------------------------------------------------
#
# Gerçekte olan: kullanıcı ağaçtan "1.5 TDCi" seçince Ford Focus'un 75
# kaydından 1'ini görüyordu. Ölçüm, ağaçtaki tüm araçlar için 2.569 kaydın
# yalnızca 156'sının (%6) ulaşılabilir olduğunu gösterdi.
#
# İki sebep birleşince oluyordu:
#   1. Kayıtların motor kodu boş olabilir -- ya arıza modelin tamamını
#      ilgilendirir, ya da kaynak motor bilgisi vermez (NHTSA'nın %78'i).
#   2. Araç ağacındaki motor adları Türkiye pazarına göre (1.5 TDCi),
#      NHTSA kayıtlarındaki ise ABD donanım adı (SD, SPORT) -- eşleşmiyor.
#
# Katı `ilike` ikisini birden eliyordu. Rapor akışı ise VEYA mantığını zaten
# kullanıyordu; aynı soruya iki ekran farklı cevap veriyordu.


def test_engine_filter_keeps_model_wide_records(db_session):
    """
    Motor kodu OLMAYAN kayıt, motor seçilse bile dönmeli.

    Gövde korozyonu ya da direksiyon kutusu arızası motora bağlı değildir;
    "1.5 TDCi seçtim" demek "modelin tamamını ilgilendiren arızaları bana
    gösterme" demek değildir.
    """
    from app.services.chronic_issue_service import search_by_vehicle

    brand = f"Marka{uuid.uuid4().hex[:6]}"
    _add_issue(db_session, brand=brand, engine_code="1.0 TSI", title="TSI zincir arızası")
    _add_issue(db_session, brand=brand, engine_code=None, title="Gövde korozyonu")

    results = search_by_vehicle(
        db_session, brand=brand, model="308", engine_code="1.0 TSI"
    )
    titles = {issue.title for issue in results}
    assert titles == {"TSI zincir arızası", "Gövde korozyonu"}, (
        f"motor kodu olmayan kayıt elendi: {titles}"
    )


def test_engine_specific_records_rank_above_model_wide(db_session):
    """
    Kullanıcı motorunu bilerek seçti; ona ÖZEL kayıt üstte olmalı.

    Modelin tamamına ait kayıtlar elenmez, sadece sonra gelir.
    """
    from app.services.chronic_issue_service import search_by_vehicle

    brand = f"Marka{uuid.uuid4().hex[:6]}"
    # Model geneli kaydı KASITLI olarak daha çok doğrulanmış: sıralamayı
    # belirleyen şey motor eşleşmesi olmalı, doğrulama sayısı değil.
    _add_issue(db_session, brand=brand, engine_code=None,
               title="Model geneli", verification_count=99)
    _add_issue(db_session, brand=brand, engine_code="1.0 TSI",
               title="Motora özel", verification_count=1)

    results = search_by_vehicle(
        db_session, brand=brand, model="308", engine_code="1.0 TSI"
    )
    assert [i.title for i in results] == ["Motora özel", "Model geneli"]


def test_engine_filter_still_excludes_other_engines(db_session):
    """
    Düzeltme filtreyi ANLAMSIZ hâle getirmemeli.

    Başka bir motorun kaydı hâlâ elenmeli -- aksi hâlde "motor seç" adımı
    hiçbir işe yaramazdı ve kullanıcıya ilgisiz arıza gösterirdik.
    """
    from app.services.chronic_issue_service import search_by_vehicle

    brand = f"Marka{uuid.uuid4().hex[:6]}"
    _add_issue(db_session, brand=brand, engine_code="1.0 TSI", title="TSI arızası")
    _add_issue(db_session, brand=brand, engine_code="1.6 TDI", title="TDI arızası")
    _add_issue(db_session, brand=brand, engine_code=None, title="Model geneli")

    results = search_by_vehicle(
        db_session, brand=brand, model="308", engine_code="1.0 TSI"
    )
    titles = {issue.title for issue in results}
    assert "TDI arızası" not in titles, "başka motorun kaydı sızdı"
    assert titles == {"TSI arızası", "Model geneli"}


def test_search_matches_report_flow_on_engine(db_session):
    """
    Arama ekranı ile rapor akışı AYNI kayıt kümesini görmeli.

    İkisi aynı soruyu soruyor ("bu araçta ne var?"); farklı cevap vermeleri
    kullanıcı için açıklanamaz. Bu test iki kod yolunun ayrışmasını yakalar.
    """
    from app.services.chronic_issue_service import search_by_vehicle
    from app.services.vehicle_report_service import build_report

    brand = f"Marka{uuid.uuid4().hex[:6]}"
    _add_issue(db_session, brand=brand, engine_code="1.0 TSI", title="TSI arızası")
    _add_issue(db_session, brand=brand, engine_code=None, title="Model geneli")
    _add_issue(db_session, brand=brand, engine_code="1.6 TDI", title="TDI arızası")

    found = len(
        search_by_vehicle(db_session, brand=brand, model="308", engine_code="1.0 TSI")
    )
    report = build_report(db_session, brand=brand, model="308", engine_code="1.0 TSI")
    assert found == report.issue_count, (
        f"arama {found} kayıt gösteriyor, rapor {report.issue_count} diyor"
    )


def test_category_summary_carries_most_verified_issues(db_session):
    """
    Kategori özeti, o sistemde NEYE bakılacağını da taşır.

    Karşılaştırma ekranı araçları ham kayıt sayısıyla değil bu kayıtlarla
    yan yana koyuyor -- sayı satış hacmini ölçer, güvenilirliği değil.
    Sıra doğrulama sayısına göre olmalı ve kategori başına sınırlı kalmalı.
    """
    from app.services.issue_category import IssueCategory
    from app.services.vehicle_report_service import TOP_ISSUES_PER_CATEGORY

    brand = f"Marka{uuid.uuid4().hex[:6]}"
    for i, count in enumerate([3, 40, 12, 7]):
        _add_issue(
            db_session,
            brand=brand,
            title=f"Motor arızası {i}",
            symptom="Motordan tıkırtı geliyor",
            probable_cause="Zincir gerdirici",
            verification_count=count,
        )

    report = build_report(db_session, brand=brand, model="308")
    engine = next(c for c in report.category_summaries if c.category is IssueCategory.ENGINE)

    assert engine.issue_count == 4
    assert [i.verification_count for i in engine.top_issues] == [40, 12, 7]
    assert len(engine.top_issues) == TOP_ISSUES_PER_CATEGORY


def test_report_never_exposes_repair_cost(client, db_session):
    """
    Rapor maliyet gostermez (2026-12-26): kayitlardaki TL araliklari tarihsiz
    ve kaynaksizdi; urunun iddiasi masraf degil, kronik ariza bilgisi.
    Kayitta maliyet DOLU olsa bile API'den cikmamali -- bos kayitla yesil
    kalan test hicbir sey kanitlamazdi, bu yuzden fixture maliyetle kuruluyor.
    """
    _add_issue(db_session, cost=(8000, 25000))
    db_session.commit()

    body = client.get(
        "/api/v1/vehicle-report", params={"brand": "Peugeot", "model": "308"}
    ).json()

    assert body["known_issues"], "rapor bos dondu; test hicbir sey sinamiyor"
    assert "estimated_cost" not in json.dumps(body)
