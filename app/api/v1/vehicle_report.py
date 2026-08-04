"""
Satın alma öncesi araç raporu ve sorgulama geçmişi uç noktaları.

Rapor hesap gerektirmez -- kronik arıza aramasıyla aynı mantık: veritabanı
halka açık bilgi sunar. Ancak kullanıcı giriş yapmışsa sorgu, geçmişine
kaydedilir (bkz. get_current_user_optional).

Rapor tamamen veritabanından deterministik üretilir; LLM çağrısı olmadığı
için rate limit de gerekmez (bkz. app/services/vehicle_report_service.py).
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_current_user_optional
from app.db.session import get_db
from app.models.maintenance import ReportQuery
from app.models.user import User
from app.schemas.maintenance import ReportQueryRead
from app.schemas.vehicle_report import VehicleReportRead
from app.services.vehicle_report_service import build_report

router = APIRouter(tags=["vehicle-report"])

# Aynı aracı arka arkaya sorgulayan kullanıcı geçmişini çöpe çevirmesin diye
# tutulan üst sınır. Bu sayının üstündeki en eski kayıtlar silinir.
_MAX_HISTORY_PER_USER = 50


@router.get("/vehicle-report", response_model=VehicleReportRead)
def get_vehicle_report(
    brand: str = Query(..., min_length=1, description="ör. Peugeot"),
    model: str = Query(..., min_length=1, description="ör. 308"),
    engine_code: str | None = Query(
        None,
        description=(
            "ör. 1.2 PureTech. Girilmesi şiddetle önerilir -- aynı modelin "
            "farklı motor versiyonları tamamen farklı kronik arıza yaşar."
        ),
    ),
    year: int | None = Query(None, ge=1950, le=2100),
    mileage_km: int | None = Query(None, ge=0, le=3_000_000),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
) -> VehicleReportRead:
    report = build_report(
        db,
        brand=brand,
        model=model,
        engine_code=engine_code,
        year=year,
        mileage_km=mileage_km,
    )

    if current_user is not None:
        _record_query(db, current_user, report)
        db.commit()

    return VehicleReportRead.model_validate(report, from_attributes=True)


def _record_query(db: Session, user: User, report) -> None:
    """
    Sorguyu geçmişe yazar ve geçmişi üst sınırda tutar.

    Raporun kendisi saklanmaz; deterministik üretildiği için girdi + özet
    yeterlidir ve kayıt açıldığında güncel veriyle yeniden hesaplanır.
    """
    db.add(
        ReportQuery(
            user_id=user.id,
            brand=report.brand,
            model=report.model,
            engine_code=report.engine_code,
            year=report.year,
            mileage_km=report.mileage_km,
            overall_score=report.overall_score,
            verdict=report.verdict,
            issue_count=len(report.known_issues),
        )
    )
    db.flush()

    stale_ids = [
        row.id
        for row in db.query(ReportQuery.id)
        .filter(ReportQuery.user_id == user.id)
        .order_by(ReportQuery.created_at.desc())
        .offset(_MAX_HISTORY_PER_USER)
        .all()
    ]
    if stale_ids:
        db.query(ReportQuery).filter(ReportQuery.id.in_(stale_ids)).delete(
            synchronize_session=False
        )


@router.get("/report-queries", response_model=list[ReportQueryRead])
def list_report_queries(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ReportQuery]:
    return list(
        db.query(ReportQuery)
        .filter(ReportQuery.user_id == current_user.id)
        .order_by(ReportQuery.created_at.desc())
        .all()
    )


@router.delete("/report-queries/{query_id}", status_code=204)
def delete_report_query(
    query_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    query = db.get(ReportQuery, query_id)
    # Başkasının kaydı için de 404 döneriz -- 403 dönmek, o id'nin var
    # olduğunu sızdırır (aynı yaklaşım vehicles/diagnosis'te de kullanılıyor).
    if query is None or query.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Sorgu kaydı bulunamadı")

    db.delete(query)
    db.commit()
    return Response(status_code=204)


@router.delete("/report-queries", status_code=204)
def clear_report_queries(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    db.query(ReportQuery).filter(ReportQuery.user_id == current_user.id).delete(
        synchronize_session=False
    )
    db.commit()
    return Response(status_code=204)
