import uuid

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.rate_limit import (
    enforce_diagnosis_rate_limit,
    enforce_quick_diagnosis_rate_limit,
)
from app.db.session import get_db
from app.models.user import User
from app.models.diagnosis import DiagnosisRequest
from app.models.vehicle import Vehicle
from app.schemas.chronic_issue import ChronicIssueRead
from app.schemas.diagnosis import (
    DiagnosisCreate,
    DiagnosisRead,
    QuickDiagnosisCreate,
    QuickDiagnosisRead,
)
from app.services.diagnosis_service import generate_diagnosis, run_diagnosis

router = APIRouter(prefix="/diagnosis", tags=["diagnosis"])


def require_llm_enabled() -> None:
    """
    LLM kapaliyken teshis ureten uclari 503 ile durdurur.

    Hiz sinirindan ve kimlik dogrulamadan ONCE calisir (dependencies
    listesinde ilk sirada): kapali bir ozellik icin kullanicinin kotasini
    yemek ya da "once giris yap" demek yanlis yonlendirir. Ayar her istekte
    okunur; get_settings() cache'li oldugu icin bu ucuzdur.
    """
    if not get_settings().llm_enabled:
        raise HTTPException(
            status_code=503,
            detail=(
                "Arıza teşhisi bu sürümde kapalı. Otorika şu an LLM kullanmıyor; "
                "satın alma öncesi rapor, arıza kodu sözlüğü ve kronik arıza "
                "listesi çalışıyor. Sunucuyu işletiyorsanız: LLM_ENABLED=true."
            ),
        )


@router.post(
    "/quick",
    response_model=QuickDiagnosisRead,
    dependencies=[
        Depends(require_llm_enabled),
        Depends(enforce_quick_diagnosis_rate_limit),
    ],
)
def quick_diagnosis(
    payload: QuickDiagnosisCreate,
    db: Session = Depends(get_db),
) -> QuickDiagnosisRead:
    """
    Garaja arac eklemeden, giris yapmadan teshis.

    Teshisi denemek icin once hesap acip arac kaydetmek ilk denemenin
    onundeki en buyuk surtunmeydi; satin alma oncesi rapor zaten bu
    deseni (herkese acik, kayit yok) kullaniyordu.

    HICBIR SEY KAYDEDILMEZ -- kullanicinin metni de. Bu hem KVKK
    acisindan en temiz yol (saklanmayan veri sizamaz), hem de
    `PUBLIC_WRITE_ROUTES` istisnasinin gerekcesi: uc POST ama durum
    degistirmiyor. Maliyet korumasi iki katmanli hiz sinirinda
    (bkz. enforce_quick_diagnosis_rate_limit).
    """
    outcome = generate_diagnosis(db, payload, payload.user_description)
    return QuickDiagnosisRead(
        status=outcome.status.value,
        llm_diagnosis=outcome.field("diagnosis_summary"),
        probable_causes=outcome.field("probable_causes"),
        confidence=outcome.field("confidence"),
        based_on_known_chronic_issue=outcome.field("based_on_known_chronic_issue"),
        estimated_cost_min_try=outcome.field("estimated_cost_min_try"),
        estimated_cost_max_try=outcome.field("estimated_cost_max_try"),
        urgency_level=outcome.field("urgency_level"),
        matched_chronic_issue=(
            ChronicIssueRead.model_validate(outcome.matched_issue)
            if outcome.matched_issue
            else None
        ),
    )


@router.post(
    "",
    response_model=DiagnosisRead,
    status_code=201,
    dependencies=[Depends(require_llm_enabled)],
)
def create_diagnosis(
    payload: DiagnosisCreate,
    db: Session = Depends(get_db),
    # LLM çağıran, maliyetli bir işlem olduğu için normal get_current_user
    # yerine rate-limit uygulayan sürümü kullanılır (bkz. app/core/rate_limit.py).
    current_user: User = Depends(enforce_diagnosis_rate_limit),
) -> DiagnosisRead:
    vehicle = db.get(Vehicle, payload.vehicle_id)
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Araç bulunamadı")
    if vehicle.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Araç bulunamadı")

    diagnosis_request = run_diagnosis(db, vehicle=vehicle, user_description=payload.user_description)
    db.commit()
    db.refresh(diagnosis_request)
    return diagnosis_request


@router.get("/{diagnosis_id}", response_model=DiagnosisRead)
def get_diagnosis(
    diagnosis_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    diagnosis_request = db.get(DiagnosisRequest, diagnosis_id)
    if diagnosis_request is None:
        raise HTTPException(status_code=404, detail="Teşhis kaydı bulunamadı")

    vehicle = db.get(Vehicle, diagnosis_request.vehicle_id)
    if vehicle is None or vehicle.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Teşhis kaydı bulunamadı")
    return diagnosis_request


@router.get("", response_model=list[DiagnosisRead])
def list_diagnoses(
    vehicle_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[DiagnosisRequest]:
    vehicle = db.get(Vehicle, vehicle_id)
    if vehicle is None or vehicle.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Araç bulunamadı")

    # joinedload olmadan, DiagnosisRead her kayit icin matched_chronic_issue'yu
    # ayri bir sorguyla cekerdi (N+1): 20 teshisli bir arac 21 sorgu demekti.
    # Tek LEFT JOIN ile hepsi bir sorguda gelir.
    return list(
        db.query(DiagnosisRequest)
        .options(joinedload(DiagnosisRequest.matched_chronic_issue))
        .filter(DiagnosisRequest.vehicle_id == vehicle_id)
        .order_by(DiagnosisRequest.created_at.desc())
        .all()
    )


@router.delete("/{diagnosis_id}", status_code=204)
def delete_diagnosis(
    vehicle_id: uuid.UUID,
    diagnosis_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Tek bir teşhis kaydını siler."""
    vehicle = db.get(Vehicle, vehicle_id)
    if vehicle is None or vehicle.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Araç bulunamadı")

    diagnosis = db.get(DiagnosisRequest, diagnosis_id)
    if diagnosis is None or diagnosis.vehicle_id != vehicle_id:
        raise HTTPException(status_code=404, detail="Teşhis kaydı bulunamadı")

    db.delete(diagnosis)
    db.commit()
    return Response(status_code=204)


@router.delete("", status_code=204)
def clear_diagnosis_history(
    vehicle_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    """
    Aracın tüm teşhis geçmişini siler.

    Yalnızca oturum sahibinin kendi aracı için çalışır; sahiplik kontrolü
    silme sorgusundan ÖNCE yapılır -- sorguya owner koşulu eklemek yerine
    aracı doğrulamak, aynı korumayı okunabilir biçimde verir.
    """
    vehicle = db.get(Vehicle, vehicle_id)
    if vehicle is None or vehicle.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Araç bulunamadı")

    db.query(DiagnosisRequest).filter(
        DiagnosisRequest.vehicle_id == vehicle_id
    ).delete(synchronize_session=False)
    db.commit()
    return Response(status_code=204)
