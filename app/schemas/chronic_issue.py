import uuid

from pydantic import BaseModel, ConfigDict

from app.models.chronic_issue import ChronicIssueConfidence, ChronicIssueSourceType


class ChronicIssueRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    brand: str
    model: str
    engine_code: str | None
    year_from: int | None
    year_to: int | None
    title: str
    symptom: str
    probable_cause: str
    estimated_cost_min_try: float | None
    estimated_cost_max_try: float | None
    source_type: ChronicIssueSourceType
    confidence: ChronicIssueConfidence
    verification_count: int


class ChronicIssueSearchResult(BaseModel):
    issue: ChronicIssueRead
    similarity: float | None = None
