import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.health_passport import HealthPassport
from app.models.user import User
from app.models.vehicle import Vehicle
from app.schemas.health_passport import HealthPassportRead
from app.services.health_score_service import recalculate_score

router = APIRouter(prefix="/health-passport", tags=["health-passport"])


def _get_owned_vehicle(db: Session, vehicle_id: uuid.UUID, current_user: User) -> Vehicle:
    vehicle = db.get(Vehicle, vehicle_id)
    if vehicle is None or vehicle.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Araç bulunamadı")
    return vehicle


@router.get("/{vehicle_id}", response_model=HealthPassportRead)
def get_health_passport(
    vehicle_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> HealthPassport:
    _get_owned_vehicle(db, vehicle_id, current_user)
    passport = db.query(HealthPassport).filter(HealthPassport.vehicle_id == vehicle_id).first()
    if passport is None:
        raise HTTPException(status_code=404, detail="Sağlık pasaportu bulunamadı")
    return passport


@router.post("/{vehicle_id}/recalculate", response_model=HealthPassportRead)
def recalculate(
    vehicle_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> HealthPassport:
    _get_owned_vehicle(db, vehicle_id, current_user)
    recalculate_score(db, vehicle_id)
    db.commit()
    passport = db.query(HealthPassport).filter(HealthPassport.vehicle_id == vehicle_id).first()
    if passport is None:
        raise HTTPException(status_code=404, detail="Sağlık pasaportu bulunamadı")
    return passport
