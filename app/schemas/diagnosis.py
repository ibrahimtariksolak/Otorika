import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.chronic_issue import ChronicIssueRead


class DiagnosisCreate(BaseModel):
    vehicle_id: uuid.UUID
    # min_length=10: frontend'deki textarea'nın kendi zorunlu minimumuyla
    # aynı (bkz. vehicles/[id]/diagnosis/new/page.tsx) -- daha yüksek bir
    # değer, istemcide geçerli sayılan bir açıklamayı backend'de 422'ye
    # düşürürdü. max_length=5000: IssueReportCreate.description ile aynı
    # tavan (bkz. app/schemas/issue_report.py) -- sınırsız serbest metin,
    # hem LLM'e giden istemi büyütüyordu hem de rate limiter dışında bir
    # maliyet/DoS yüzeyiydi.
    user_description: str = Field(..., min_length=10, max_length=5000)


class QuickDiagnosisCreate(BaseModel):
    """
    Garaja arac eklemeden teshis -- arac bilgisi istekle birlikte gelir.

    Sinirlar Vehicle/VehicleReport ile ayni; metin sinirlari DiagnosisCreate
    ile ayni (gerekce orada).
    """

    brand: str = Field(..., min_length=1, max_length=100)
    model: str = Field(..., min_length=1, max_length=100)
    engine_code: str | None = Field(None, max_length=50)
    year: int | None = Field(None, ge=1950, le=2100)
    mileage_km: int | None = Field(None, ge=0, le=3_000_000)
    user_description: str = Field(..., min_length=10, max_length=5000)


class QuickDiagnosisRead(BaseModel):
    """
    Kaydedilmeyen teshis sonucu. `id` yok, cunku hicbir sey saklanmiyor --
    kullanicinin metni de dahil. Sonucu tutmak isteyen araci garajina ekler.
    """

    status: str
    llm_diagnosis: str | None = None
    probable_causes: list[str] | None = None
    confidence: str | None = None
    based_on_known_chronic_issue: bool | None = None
    estimated_cost_min_try: float | None = None
    estimated_cost_max_try: float | None = None
    urgency_level: str | None = None
    matched_chronic_issue: ChronicIssueRead | None = None


class DiagnosisRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    vehicle_id: uuid.UUID
    user_description: str
    matched_chronic_issue_id: uuid.UUID | None
    matched_chronic_issue: ChronicIssueRead | None = None
    llm_diagnosis: str | None
    probable_causes: list[str] | None = None
    confidence: str | None = None
    based_on_known_chronic_issue: bool | None = None
    estimated_cost_min_try: float | None
    estimated_cost_max_try: float | None
    urgency_level: str | None
    status: str
