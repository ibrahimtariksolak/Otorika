import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.health_passport import HealthPassport
from app.models.user import User
from app.models.vehicle import Vehicle
from app.schemas.vehicle import VehicleCreate, VehicleRead

router = APIRouter(prefix="/vehicles", tags=["vehicles"])


@router.post("", response_model=VehicleRead, status_code=201)
def create_vehicle(
    payload: VehicleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Vehicle:
    vehicle = Vehicle(owner_id=current_user.id, **payload.model_dump())
    db.add(vehicle)
    db.flush()

    # Her araç oluşturulduğunda otomatik olarak bir sağlık pasaportu açılır (skor: 100).
    db.add(HealthPassport(vehicle_id=vehicle.id, score=100))

    db.commit()
    db.refresh(vehicle)
    return vehicle


@router.get("/{vehicle_id}", response_model=VehicleRead)
def get_vehicle(
    vehicle_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Vehicle:
    vehicle = db.get(Vehicle, vehicle_id)
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Araç bulunamadı")
    if vehicle.owner_id != current_user.id:
        # 403 yerine 404: aracın var olup olmadığını başkasının hesabından
        # sorgulayarak tespit etmeyi (enumeration) zorlaştırır.
        raise HTTPException(status_code=404, detail="Araç bulunamadı")
    return vehicle


@router.get("", response_model=list[VehicleRead])
def list_vehicles(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
) -> list[Vehicle]:
    return list(db.query(Vehicle).filter(Vehicle.owner_id == current_user.id).all())
