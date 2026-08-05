"""
Bakım / gider takibi uç noktaları (araç günlüğü).

Neden önemli: teşhis tek seferlik bir işlemdir, bakım kaydı süreklidir.
Kullanıcıyı uygulamaya geri getiren asıl özellik budur. Ayrıca satarken
"tam bakım geçmişi" çıktısı üretilebilir -- bu tek başına bir satış argümanı.

Tüm uç noktalar araç sahipliğini doğrular: başkasının aracına ait kayıtlara
erişim 404 döner (403 değil -- 403, o aracın var olduğunu sızdırırdı).
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.maintenance import MaintenanceRecord
from app.models.user import User
from app.models.vehicle import Vehicle
from app.schemas.maintenance import (
    MaintenanceRecordCreate,
    MaintenanceRecordRead,
    MaintenanceRecordUpdate,
    MaintenanceSummary,
)

router = APIRouter(prefix="/vehicles/{vehicle_id}/maintenance", tags=["maintenance"])


def _owned_vehicle(db: Session, vehicle_id: uuid.UUID, user: User) -> Vehicle:
    vehicle = db.get(Vehicle, vehicle_id)
    if vehicle is None or vehicle.owner_id != user.id:
        raise HTTPException(status_code=404, detail="Araç bulunamadı")
    return vehicle


@router.post("", response_model=MaintenanceRecordRead, status_code=201)
def create_maintenance_record(
    vehicle_id: uuid.UUID,
    payload: MaintenanceRecordCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MaintenanceRecord:
    vehicle = _owned_vehicle(db, vehicle_id, current_user)

    record = MaintenanceRecord(
        vehicle_id=vehicle.id,
        type=payload.type,
        title=payload.title.strip(),
        performed_on=payload.performed_on,
        mileage_km=payload.mileage_km,
        cost_try=payload.cost_try,
        service_name=(payload.service_name or "").strip() or None,
        notes=(payload.notes or "").strip() or None,
    )
    db.add(record)

    # Bakım kaydındaki kilometre aracın kayıtlı kilometresinden büyükse aracı
    # da güncelle -- kullanıcıyı aynı bilgiyi iki yere girmeye zorlamamak için.
    if payload.mileage_km is not None and payload.mileage_km > (vehicle.mileage_km or 0):
        vehicle.mileage_km = payload.mileage_km
        db.add(vehicle)

    db.commit()
    db.refresh(record)
    return record


@router.get("", response_model=list[MaintenanceRecordRead])
def list_maintenance_records(
    vehicle_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[MaintenanceRecord]:
    _owned_vehicle(db, vehicle_id, current_user)
    return list(
        db.query(MaintenanceRecord)
        .filter(MaintenanceRecord.vehicle_id == vehicle_id)
        .order_by(MaintenanceRecord.performed_on.desc(), MaintenanceRecord.created_at.desc())
        .all()
    )


@router.get("/summary", response_model=MaintenanceSummary)
def maintenance_summary(
    vehicle_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MaintenanceSummary:
    """
    Araç detayında gösterilecek özet.

    Tek bir toplama sorgusuyla hesaplanır -- listeyi çekip Python'da toplamak
    kayıt sayısı arttıkça gereksiz veri taşırdı.
    """
    _owned_vehicle(db, vehicle_id, current_user)

    row = (
        db.query(
            func.count(MaintenanceRecord.id),
            func.coalesce(func.sum(MaintenanceRecord.cost_try), 0),
            func.max(MaintenanceRecord.performed_on),
            func.max(MaintenanceRecord.mileage_km),
        )
        .filter(MaintenanceRecord.vehicle_id == vehicle_id)
        .one()
    )

    return MaintenanceSummary(
        record_count=row[0] or 0,
        total_cost_try=float(row[1] or 0),
        last_performed_on=row[2],
        last_mileage_km=row[3],
    )


@router.patch("/{record_id}", response_model=MaintenanceRecordRead)
def update_maintenance_record(
    vehicle_id: uuid.UUID,
    record_id: uuid.UUID,
    payload: MaintenanceRecordUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MaintenanceRecord:
    _owned_vehicle(db, vehicle_id, current_user)

    record = db.get(MaintenanceRecord, record_id)
    if record is None or record.vehicle_id != vehicle_id:
        raise HTTPException(status_code=404, detail="Bakım kaydı bulunamadı")

    # exclude_unset: gönderilmeyen alan değişmemeli. Bu olmadan kullanıcı
    # yalnızca tutarı düzeltirken notunu ve servis adını silmiş olurdu.
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(record, field, value)

    db.commit()
    db.refresh(record)
    return record


@router.delete("/{record_id}", status_code=204)
def delete_maintenance_record(
    vehicle_id: uuid.UUID,
    record_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    _owned_vehicle(db, vehicle_id, current_user)

    record = db.get(MaintenanceRecord, record_id)
    if record is None or record.vehicle_id != vehicle_id:
        raise HTTPException(status_code=404, detail="Bakım kaydı bulunamadı")

    db.delete(record)
    db.commit()
    return Response(status_code=204)
