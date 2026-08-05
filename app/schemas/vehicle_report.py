"""Satın alma öncesi araç raporu şemaları."""
from pydantic import BaseModel, ConfigDict

from app.schemas.chronic_issue import ChronicIssueRead


class CategoryScoreRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    category: str
    label: str
    # null = veritabanında bu sisteme ait kayıt yok. Arayüz bunu 100 gibi
    # değil, nötr "kayıt yok" olarak göstermelidir -- "veri yok" ile
    # "sorun yok" aynı şey değil.
    score: int | None
    issue_count: int


class VehicleReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    brand: str
    model: str
    engine_code: str | None
    year: int | None
    mileage_km: int | None

    # 0-100. DİKKAT: verdict "veri_yok" ise bu alan anlamsızdır (100 döner)
    # ve gösterilmemelidir -- kayıt bulunamaması "araç temiz" demek değil.
    overall_score: int
    # "alinabilir" | "pazarlikla_alinir" | "dikkatli_olun" | "veri_yok"
    verdict: str
    verdict_reason: str

    known_issues: list[ChronicIssueRead]
    category_scores: list[CategoryScoreRead]
    top_risks: list[ChronicIssueRead]
    seller_questions: list[str]
    inspection_checklist: list[str]

    total_verifications: int
    # "low" | "medium" | "high" -- raporun kaç kayda dayandığının dürüst özeti
    data_confidence: str
