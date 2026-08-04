"""Yönetici paneli şemaları."""
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.chronic_issue import ChronicIssueConfidence


class ModerationQueueItem(BaseModel):
    """Moderasyon kuyruğundaki bir kullanıcı bildirimi."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    brand: str
    model: str
    engine_code: str | None
    year: int | None
    mileage_km: int | None
    title: str | None
    description: str
    created_at: datetime

    is_moderated: bool
    is_approved: bool
    moderator_note: str | None
    moderated_at: datetime | None

    # Bildirimi gönderen kullanıcının e-postası. Moderatörün aynı
    # kişiden gelen seri bildirimleri fark edebilmesi için gerekli.
    reporter_email: str | None = None


class ApproveReportRequest(BaseModel):
    """
    Bildirimi onaylarken oluşturulacak kronik arıza kaydının alanları.

    Moderatör kullanıcının ham metnini olduğu gibi yayınlamaz; başlığı,
    belirtiyi ve olası nedeni düzenleyerek yayınlanabilir hale getirir.
    Bu, veritabanının kalite iddiasının pratikteki karşılığıdır.
    """

    title: str = Field(..., min_length=3, max_length=255)
    symptom: str = Field(..., min_length=10)
    probable_cause: str = Field(..., min_length=10)
    engine_code: str | None = Field(None, max_length=50)
    year_from: int | None = Field(None, ge=1950, le=2100)
    year_to: int | None = Field(None, ge=1950, le=2100)
    estimated_cost_min_try: float | None = Field(None, ge=0)
    estimated_cost_max_try: float | None = Field(None, ge=0)
    confidence: ChronicIssueConfidence = ChronicIssueConfidence.LOW
    moderator_note: str | None = Field(None, max_length=1000)


class RejectReportRequest(BaseModel):
    # Ret gerekçesi zorunlu: gerekçesiz ret, hem kullanıcıya hem ileride
    # kararı gözden geçirecek kişiye hiçbir şey söylemez.
    moderator_note: str = Field(..., min_length=3, max_length=1000)


class AdminStats(BaseModel):
    user_count: int
    vehicle_count: int
    chronic_issue_count: int
    diagnosis_count: int
    report_query_count: int
    confirmation_count: int

    pending_report_count: int
    approved_report_count: int
    rejected_report_count: int


class TopQueriedVehicle(BaseModel):
    brand: str
    model: str
    query_count: int
