"""
Satın alma öncesi rapor ve arıza kategorilendirme testleri.

Bu iki bileşenin testi özellikle önemli çünkü rapor deterministik --
yani "aynı girdi hep aynı çıktıyı verir" iddiası test edilebilir bir
iddiadır ve regresyonu testle yakalanabilir. LLM'e bağlansaydı bu
mümkün olmayacaktı.
"""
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


def test_report_with_no_matching_issues_returns_veri_yok(db_session):
    report = build_report(
        db_session, brand=f"Marka{uuid.uuid4().hex[:6]}", model="Model", engine_code=None
    )
    assert report.verdict == "veri_yok"
    assert report.known_issues == []
    assert report.overall_score == 100
    # Kayıt yokken bile genel kontrol maddeleri ve sorular dönmeli.
    assert len(report.seller_questions) >= 2
    assert any("OBD" in item for item in report.inspection_checklist)


def test_report_finds_issue_and_scores_category(db_session):
    brand = f"Marka{uuid.uuid4().hex[:6]}"
    _add_issue(db_session, brand=brand)

    report = build_report(
        db_session, brand=brand, model="308", engine_code="1.2 PureTech", year=2018
    )

    assert len(report.known_issues) == 1
    engine = next(c for c in report.category_scores if c.category is IssueCategory.ENGINE)
    assert engine.issue_count == 1
    assert engine.score < 100

    # Kaydı olmayan kategoriler 100 puanla listelenmeli -- kullanıcı
    # "elektrik tarafı temiz" bilgisini de görmeli.
    electrical = next(
        c for c in report.category_scores if c.category is IssueCategory.ELECTRICAL
    )
    assert electrical.score == 100
    assert electrical.issue_count == 0


def test_report_higher_mileage_lowers_score(db_session):
    brand = f"Marka{uuid.uuid4().hex[:6]}"
    _add_issue(db_session, brand=brand)

    low = build_report(db_session, brand=brand, model="308", mileage_km=40_000)
    high = build_report(db_session, brand=brand, model="308", mileage_km=280_000)

    assert high.overall_score < low.overall_score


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

    assert first.overall_score == second.overall_score
    assert first.verdict == second.verdict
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
    assert body["verdict"] == "veri_yok"
    assert "category_scores" in body
    assert "seller_questions" in body


def test_report_endpoint_rejects_missing_brand(client):
    resp = client.get("/api/v1/vehicle-report", params={"model": "308"})
    assert resp.status_code == 422, resp.text
