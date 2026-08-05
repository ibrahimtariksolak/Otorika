"""
Satın alma öncesi araç raporu şemaları.

PUAN YOK -- bilinçli bir karar. Rapor eskiden 0-100 arası bir skor ve
"ALINABİLİR / DİKKATLİ OLUN" hükmü döndürüyordu; ikisi de kaldırıldı.
Gerekçe `app/services/vehicle_report_service.py` başlığında.

Kısaca: şikayet sayısı bir kesirin yalnızca PAYI. Kaç aracın yolda
olduğunu bilmediğimiz için "34 kayıt"ın ne kadar kötü olduğunu
söyleyemeyiz -- ve en çok satan araç en çok şikayeti topladığı için
skor, güvenilirliği değil satış hacmini ölçüyordu.
"""
from pydantic import BaseModel, ConfigDict

from app.schemas.chronic_issue import ChronicIssueRead


class CategorySummaryRead(BaseModel):
    """Bir sistemde kaç kayıt olduğu. Puan alanı BİLEREK yok."""

    model_config = ConfigDict(from_attributes=True)

    category: str
    label: str
    issue_count: int
    # Fren ve direksiyon/süspansiyon: bu kategorilerdeki kayıt, sayıdan
    # bağımsız olarak ayrıca vurgulanır -- yolda kalma değil kaza riski.
    safety_critical: bool


class VehicleReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    brand: str
    model: str
    engine_code: str | None
    year: int | None
    mileage_km: int | None

    known_issues: list[ChronicIssueRead]
    category_summaries: list[CategorySummaryRead]
    top_risks: list[ChronicIssueRead]
    seller_questions: list[str]
    inspection_checklist: list[str]

    # --- Veri kapsamı ---------------------------------------------------
    #
    # Rapor puan vermediği için, "ne kadar bilgiye dayanıyor" sorusunun
    # cevabını açıkça vermek zorunda. Arayüz bu sayıları göstermelidir.
    issue_count: int
    # Seçilen motora AİT kayıt sayısı.
    engine_specific_count: int
    # Motoru belirtilmemiş, model geneline ait kayıt sayısı. NHTSA
    # verisinin %77'sinde motor kodu yok; bunları "senin motorunun sorunu"
    # gibi sunmak yanıltıcı olurdu.
    model_wide_count: int
    safety_critical_count: int

    total_verifications: int
    # "low" | "medium" | "high" -- raporun kaç kayda dayandığının dürüst özeti
    data_confidence: str
