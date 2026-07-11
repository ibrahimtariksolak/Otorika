import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.valuation import DiagnosisRequest
from app.models.vehicle import Vehicle
from app.schemas.diagnosis import DiagnosisCreate, DiagnosisRead
from app.services.diagnosis_service import run_diagnosis

router = APIRouter(prefix="/diagnosis", tags=["diagnosis"])


@router.post("", response_model=DiagnosisRead, status_code=201)
def create_diagnosis(payload: DiagnosisCreate, db: Session = Depends(get_db)) -> DiagnosisRead:
    vehicle = db.get(Vehicle, payload.vehicle_id)
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Araç bulunamadı")

    diagnosis_request = run_diagnosis(db, vehicle=vehicle, user_description=payload.user_description)
    db.commit()
    db.refresh(diagnosis_request)
    return diagnosis_request


@router.get("/{diagnosis_id}", response_model=DiagnosisRead)
def get_diagnosis(diagnosis_id: uuid.UUID, db: Session = Depends(get_db)):
    diagnosis_request = db.get(DiagnosisRequest, diagnosis_id)
    if diagnosis_request is None:
        raise HTTPException(status_code=404, detail="Teşhis kaydı bulunamadı")
    return diagnosis_request
