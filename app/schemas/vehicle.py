import uuid

from pydantic import BaseModel, ConfigDict


class VehicleBase(BaseModel):
    brand: str
    model: str
    engine_code: str | None = None
    year: int
    mileage_km: int = 0
    plate: str | None = None
    vin: str | None = None


class VehicleCreate(VehicleBase):
    pass


class VehicleRead(VehicleBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    owner_id: uuid.UUID
