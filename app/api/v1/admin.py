"""
Yönetici paneli uç noktaları.

Güvenlik sınırı: her uç nokta `require_admin` kullanır. Arayüzde /admin
bağlantısını gizlemek bir önlem DEĞİLDİR -- kullanıcı adrese elle gidebilir
ya da API'yi doğrudan çağırabilir. Yetki kontrolü yalnızca burada anlamlıdır.

Bu modülün varlık sebebi somut bir boşluktu: `/issue-reports` ile kullanıcı
arıza bildiriyordu ama bildirimleri işleyecek hiçbir uç nokta yoktu. Kayıtlar
`is_moderated=false` olarak birikiyor, hiçbir zaman kronik arıza veritabanına
geçmiyordu -- yani özelliğin yarısı eksikti.
"""
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.chronic_issue import (
    ChronicIssue,
    ChronicIssueReport,
    ChronicIssueSourceType,
)
from app.models.issue_confirmation import IssueConfirmation
from app.models.maintenance import ReportQuery
from app.models.user import User
from app.models.diagnosis import DiagnosisRequest
from app.models.vehicle import Vehicle
from app.schemas.admin import (
    AdminStats,
    ApproveReportRequest,
    ModerationQueueItem,
    RejectReportRequest,
    TopQueriedVehicle,
)
from app.schemas.chronic_issue import ChronicIssueRead
from app.services.embedding_service import get_embedding_provider

router = APIRouter(prefix="/admin", tags=["admin"])


def _to_queue_item(report: ChronicIssueReport, email: str | None) -> ModerationQueueItem:
    item = ModerationQueueItem.model_validate(report, from_attributes=True)
    item.reporter_email = email
    return item


@router.get("/issue-reports", response_model=list[ModerationQueueItem])
def list_issue_reports(
    status_filter: str = Query(
        "pending",
        alias="status",
        pattern="^(pending|approved|rejected|all)$",
        description="pending | approved | rejected | all",
    ),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> list[ModerationQueueItem]:
    # Bildirim + gönderen e-postası tek sorguda; ayrı ayrı çekmek
    # kuyruk uzadıkça N+1'e dönerdi.
    stmt = (
        select(ChronicIssueReport, User.email)
        .join(User, User.id == ChronicIssueReport.reporter_id)
        .order_by(ChronicIssueReport.created_at.desc())
    )
    if status_filter == "pending":
        stmt = stmt.where(ChronicIssueReport.is_moderated.is_(False))
    elif status_filter == "approved":
        stmt = stmt.where(
            ChronicIssueReport.is_moderated.is_(True),
            ChronicIssueReport.is_approved.is_(True),
        )
    elif status_filter == "rejected":
        stmt = stmt.where(
            ChronicIssueReport.is_moderated.is_(True),
            ChronicIssueReport.is_approved.is_(False),
        )

    return [_to_queue_item(report, email) for report, email in db.execute(stmt).all()]


@router.post("/issue-reports/{report_id}/approve", response_model=ChronicIssueRead)
def approve_issue_report(
    report_id: uuid.UUID,
    payload: ApproveReportRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> ChronicIssue:
    """
    Bildirimi onaylar ve kronik arıza veritabanına GEÇİRİR.

    Kullanıcının ham metni olduğu gibi yayınlanmaz: moderatör başlığı,
    belirtiyi ve olası nedeni düzenleyerek gönderir. Veritabanının kalite
    iddiasının pratikteki karşılığı bu adımdır.
    """
    report = db.get(ChronicIssueReport, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Bildirim bulunamadı")
    if report.is_moderated:
        raise HTTPException(status_code=409, detail="Bu bildirim zaten sonuçlandırılmış")

    provider = get_embedding_provider()
    embedding_text = f"{payload.title}. {payload.symptom} {payload.probable_cause}"

    issue = ChronicIssue(
        brand=report.brand,
        model=report.model,
        engine_code=(payload.engine_code or report.engine_code or "").strip() or None,
        year_from=payload.year_from,
        year_to=payload.year_to,
        title=payload.title.strip(),
        symptom=payload.symptom.strip(),
        probable_cause=payload.probable_cause.strip(),
        estimated_cost_min_try=payload.estimated_cost_min_try,
        estimated_cost_max_try=payload.estimated_cost_max_try,
        # Kullanıcıdan gelen kayıt topluluk kaynaklıdır; editoryel ya da
        # NHTSA kaydıyla aynı kovaya konmaz.
        source_type=ChronicIssueSourceType.COMMUNITY,
        source_note=(
            "Kullanıcı bildirimi, moderasyondan geçmiştir. "
            f"Bildirim tarihi: {report.created_at:%d.%m.%Y}."
        ),
        confidence=payload.confidence,
        # Tek bir kullanıcı bildirimi = tek doğrulama. Sayı "ben de yaşadım"
        # oylarıyla gerçekten artacak.
        verification_count=1,
        embedding=provider.embed(embedding_text),
    )
    db.add(issue)
    db.flush()

    report.is_moderated = True
    report.is_approved = True
    report.moderator_note = payload.moderator_note
    report.moderated_by_id = admin.id
    report.moderated_at = datetime.now(timezone.utc)
    report.chronic_issue_id = issue.id
    db.add(report)

    db.commit()
    db.refresh(issue)
    return issue


@router.post("/issue-reports/{report_id}/reject", response_model=ModerationQueueItem)
def reject_issue_report(
    report_id: uuid.UUID,
    payload: RejectReportRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> ModerationQueueItem:
    report = db.get(ChronicIssueReport, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Bildirim bulunamadı")
    if report.is_moderated:
        raise HTTPException(status_code=409, detail="Bu bildirim zaten sonuçlandırılmış")

    report.is_moderated = True
    report.is_approved = False
    report.moderator_note = payload.moderator_note.strip()
    report.moderated_by_id = admin.id
    report.moderated_at = datetime.now(timezone.utc)
    db.add(report)
    db.commit()
    db.refresh(report)

    email = db.query(User.email).filter(User.id == report.reporter_id).scalar()
    return _to_queue_item(report, email)


@router.get("/stats", response_model=AdminStats)
def get_stats(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> AdminStats:
    def count(model) -> int:
        return int(db.query(func.count(model.id)).scalar() or 0)

    pending = int(
        db.query(func.count(ChronicIssueReport.id))
        .filter(ChronicIssueReport.is_moderated.is_(False))
        .scalar()
        or 0
    )
    approved = int(
        db.query(func.count(ChronicIssueReport.id))
        .filter(
            ChronicIssueReport.is_moderated.is_(True),
            ChronicIssueReport.is_approved.is_(True),
        )
        .scalar()
        or 0
    )
    rejected = int(
        db.query(func.count(ChronicIssueReport.id))
        .filter(
            ChronicIssueReport.is_moderated.is_(True),
            ChronicIssueReport.is_approved.is_(False),
        )
        .scalar()
        or 0
    )

    return AdminStats(
        user_count=count(User),
        vehicle_count=count(Vehicle),
        chronic_issue_count=count(ChronicIssue),
        diagnosis_count=count(DiagnosisRequest),
        report_query_count=count(ReportQuery),
        confirmation_count=count(IssueConfirmation),
        pending_report_count=pending,
        approved_report_count=approved,
        rejected_report_count=rejected,
    )


@router.get("/stats/top-vehicles", response_model=list[TopQueriedVehicle])
def top_queried_vehicles(
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> list[TopQueriedVehicle]:
    """
    En çok rapor sorgusu yapılan araçlar.

    Veri stratejisi için doğrudan kullanışlı: çok sorgulanan ama az kaydı
    olan bir araç, veritabanında öncelikli doldurulması gereken boşluktur.
    """
    rows = (
        db.query(
            ReportQuery.brand,
            ReportQuery.model,
            func.count(ReportQuery.id).label("query_count"),
        )
        .group_by(ReportQuery.brand, ReportQuery.model)
        .order_by(func.count(ReportQuery.id).desc())
        .limit(limit)
        .all()
    )
    return [
        TopQueriedVehicle(brand=row[0], model=row[1], query_count=int(row[2]))
        for row in rows
    ]
