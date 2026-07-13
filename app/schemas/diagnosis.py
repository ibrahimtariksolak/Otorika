import uuid

from pydantic import BaseModel, ConfigDict

from app.schemas.chronic_issue import ChronicIssueRead


class DiagnosisCreate(BaseModel):
    vehicle_id: uuid.UUID
    user_description: str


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
