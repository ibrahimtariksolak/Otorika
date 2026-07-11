import uuid

from pydantic import BaseModel, ConfigDict


class ListingCreate(BaseModel):
    brand: str
    model: str
    year: int
    mileage_km: int
    asking_price_try: float
    vehicle_id: uuid.UUID | None = None


class ValuationReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    listing_id: uuid.UUID
    predicted_price_try: float
    price_deviation_pct: float | None
    risk_score: int
    chronic_issue_warning: str | None
