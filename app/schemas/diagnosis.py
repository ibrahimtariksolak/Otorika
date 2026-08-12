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
