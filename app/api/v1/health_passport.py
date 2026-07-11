import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.health_passport import HealthPassport
from app.schemas.health_passport import HealthPassportRead
from app.services.health_score_service import recalculate_score

router = APIRouter(prefix="/health-passport", tags=["health-passport"])


@router.get("/{vehicle_id}", response_model=HealthPassportRead)
def get_health_passport(vehicle_id: uuid.UUID, db: Session = Depends(get_db)) -> HealthPassport:
    passport = db.query(HealthPassport).filter(HealthPassport.vehicle_id == vehicle_id).first()
    if passport is None:
        raise HTTPException(status_code=404, detail="Sağlık pasaportu bulunamadı")
    return passport


@router.post("/{vehicle_id}/recalculate", response_model=HealthPassportRead)
def recalculate(vehicle_id: uuid.UUID, db: Session = Depends(get_db)) -> HealthPassport:
    recalculate_score(db, vehicle_id)
    db.commit()
    passport = db.query(HealthPassport).filter(HealthPassport.vehicle_id == vehicle_id).first()
    if passport is None:
        raise HTTPException(status_code=404, detail="Sağlık pasaportu bulunamadı")
    return passport
