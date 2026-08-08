import uuid

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.health_passport import HealthPassport
from app.models.maintenance import MaintenanceRecord
from app.models.user import User
from app.models.diagnosis import DiagnosisRequest
from app.models.vehicle import Vehicle
from app.schemas.vehicle import VehicleCreate, VehicleRead, VehicleUpdate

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


def _owned_vehicle(db: Session, vehicle_id: uuid.UUID, current_user: User) -> Vehicle:
    """
    Aracı getirir ve sahipliği doğrular.

    Başkasının aracı için 403 değil 404 döner: 403, aracın var olduğunu
    doğrulayacağı için başka bir hesabın araç kimliklerini tespit etmeye
    (enumeration) yarardı.
    """
    vehicle = db.get(Vehicle, vehicle_id)
    if vehicle is None or vehicle.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Araç bulunamadı")
    return vehicle


@router.patch("/{vehicle_id}", response_model=VehicleRead)
def update_vehicle(
    vehicle_id: uuid.UUID,
    payload: VehicleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Vehicle:
    vehicle = _owned_vehicle(db, vehicle_id, current_user)

    # exclude_unset: gönderilmeyen alanlar değişmemeli. exclude_unset
    # olmadan Pydantic varsayılanları (None) yazılır ve kullanıcı yalnızca
    # kilometre güncellerken plakasını silmiş olurdu.
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(vehicle, field, value)

    db.commit()
    db.refresh(vehicle)
    return vehicle


@router.delete("/{vehicle_id}", status_code=204)
def delete_vehicle(
    vehicle_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    """
    Aracı ve ona bağlı tüm kayıtları siler.

    Bağlı kayıtlar (sağlık pasaportu, bakım geçmişi, teşhisler) aracın
    kendisi olmadan anlamsızdır; yetim kalmalarına izin vermek veritabanında
    erişilemeyen ama yer kaplayan veri bırakırdı. İlişkilerde cascade tanımlı
    değilse burada elle temizliyoruz.
    """
    vehicle = _owned_vehicle(db, vehicle_id, current_user)

    db.query(HealthPassport).filter(HealthPassport.vehicle_id == vehicle.id).delete(
        synchronize_session=False
    )
    db.query(MaintenanceRecord).filter(
        MaintenanceRecord.vehicle_id == vehicle.id
    ).delete(synchronize_session=False)
    db.query(DiagnosisRequest).filter(DiagnosisRequest.vehicle_id == vehicle.id).delete(
        synchronize_session=False
    )

    db.delete(vehicle)
    db.commit()
    return Response(status_code=204)
