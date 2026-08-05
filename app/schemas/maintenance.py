"""Bakım kaydı ve sorgulama geçmişi şemaları."""
import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.maintenance import MaintenanceType


class MaintenanceRecordCreate(BaseModel):
    type: MaintenanceType = MaintenanceType.PERIODIC
    title: str = Field(..., min_length=2, max_length=255, description="ör. Yağ ve filtre değişimi")
    performed_on: date
    mileage_km: int | None = Field(None, ge=0, le=3_000_000)
    cost_try: float | None = Field(None, ge=0, le=10_000_000)
    service_name: str | None = Field(None, max_length=255)
    notes: str | None = Field(None, max_length=2000)


class MaintenanceRecordUpdate(BaseModel):
    """
    Kısmi güncelleme (PATCH). Tüm alanlar opsiyonel; yalnızca gönderilenler
    değişir -- kullanıcı sadece tutarı düzeltirken notunu kaybetmemeli.

    Doğrulama sınırları Create ile aynı: güncellemede gevşetilirse kayıt
    önce geçerli açılıp sonra geçersiz hâle getirilebilirdi.
    """

    type: MaintenanceType | None = None
    title: str | None = Field(None, min_length=2, max_length=255)
    performed_on: date | None = None
    mileage_km: int | None = Field(None, ge=0, le=3_000_000)
    cost_try: float | None = Field(None, ge=0, le=10_000_000)
    service_name: str | None = Field(None, max_length=255)
    notes: str | None = Field(None, max_length=2000)


class MaintenanceRecordRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    vehicle_id: uuid.UUID
    type: MaintenanceType
    title: str
    performed_on: date
    mileage_km: int | None
    cost_try: float | None
    service_name: str | None
    notes: str | None
    created_at: datetime


class MaintenanceSummary(BaseModel):
    """Araç detayında gösterilen özet — liste tek tek dolaşılmadan okunabilsin."""

    record_count: int
    total_cost_try: float
    last_performed_on: date | None
    last_mileage_km: int | None


class ReportQueryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    brand: str
    model: str
    engine_code: str | None
    year: int | None
    mileage_km: int | None
    overall_score: int
    verdict: str
    issue_count: int
    created_at: datetime
