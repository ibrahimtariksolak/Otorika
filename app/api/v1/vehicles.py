import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.health_passport import HealthPassport
from app.models.vehicle import Vehicle
from app.schemas.vehicle import VehicleCreate, VehicleRead

router = APIRouter(prefix="/vehicles", tags=["vehicles"])

# NOT: Auth modülü henüz kurulmadı (bkz. README "Sonraki adımlar").
# Gerçek kimlik doğrulama entegre edilene kadar owner_id geçici olarak
# request body'den okunur; bu satır auth eklendiğinde kaldırılmalıdır.
TEMP_OWNER_ID_HEADER_NOTE = "auth modülü eklendiğinde current_user'dan alınacak"


@router.post("", response_model=VehicleRead, status_code=201)
def create_vehicle(
    payload: VehicleCreate, owner_id: uuid.UUID, db: Session = Depends(get_db)
) -> Vehicle:
    vehicle = Vehicle(owner_id=owner_id, **payload.model_dump())
    db.add(vehicle)
    db.flush()

    # Her araç oluşturulduğunda otomatik olarak bir sağlık pasaportu açılır (skor: 100).
    db.add(HealthPassport(vehicle_id=vehicle.id, score=100))

    db.commit()
    db.refresh(vehicle)
    return vehicle


@router.get("/{vehicle_id}", response_model=VehicleRead)
def get_vehicle(vehicle_id: uuid.UUID, db: Session = Depends(get_db)) -> Vehicle:
    vehicle = db.get(Vehicle, vehicle_id)
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Araç bulunamadı")
    return vehicle


@router.get("", response_model=list[VehicleRead])
def list_vehicles(owner_id: uuid.UUID, db: Session = Depends(get_db)) -> list[Vehicle]:
    return list(db.query(Vehicle).filter(Vehicle.owner_id == owner_id).all())
