"""
Modül D (crowdsource) — kullanıcıların gönderdiği kronik arıza bildirimleri.

Neden ayrı bir tablo/uç nokta: Kullanıcı bildirimleri doğrulanmamış veridir.
Doğrudan `chronic_issues` tablosuna yazılsalardı, RAG teşhis motoru
doğrulanmamış iddiaları "bilinen kronik arıza" diye Claude'a bağlam olarak
verirdi. Bu yüzden bildirimler `chronic_issue_reports` tablosunda bekler ve
ancak moderasyondan geçtikten sonra ana veritabanına aktarılır.

Uç noktalar:
    POST /issue-reports        -> yeni bildirim (auth gerekli, rate-limit'li)
    GET  /issue-reports/mine   -> kullanıcının kendi bildirimleri ve durumları
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.rate_limit import enforce_issue_report_rate_limit
from app.db.session import get_db
from app.models.chronic_issue import ChronicIssueReport
from app.models.user import User
from app.schemas.issue_report import IssueReportCreate, IssueReportRead
# seed/ normalde offline NHTSA hattı için ama redact_free_text jenerik ve
# tekrar kullanılabilir -- bkz. seed/redact.py başlığındaki gerekçe. Aynı
# maskeleme burada da gerekli: description serbest metindir ve moderasyon
# panelinde adminlere olduğu gibi gösteriliyordu (bkz. app/schemas/admin.py
# ModerationQueueItem).
from seed.redact import redact_free_text

router = APIRouter(prefix="/issue-reports", tags=["issue-reports"])


@router.post("", response_model=IssueReportRead, status_code=201)
def create_issue_report(
    payload: IssueReportCreate,
    db: Session = Depends(get_db),
    # Spam'e karşı rate limit: tek bir kullanıcı veritabanını
    # çöp bildirimlerle dolduramasın (bkz. app/core/rate_limit.py).
    current_user: User = Depends(enforce_issue_report_rate_limit),
) -> ChronicIssueReport:
    report = ChronicIssueReport(
        reporter_id=current_user.id,
        brand=payload.brand.strip(),
        model=payload.model.strip(),
        engine_code=(payload.engine_code or "").strip() or None,
        year=payload.year,
        mileage_km=payload.mileage_km,
        title=(payload.title or "").strip() or None,
        description=redact_free_text(payload.description.strip()),
        # Yeni bildirim her zaman moderasyon bekler.
        is_moderated=False,
        is_approved=False,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


@router.get("/mine", response_model=list[IssueReportRead])
def list_my_issue_reports(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ChronicIssueReport]:
    return list(
        db.query(ChronicIssueReport)
        .filter(ChronicIssueReport.reporter_id == current_user.id)
        .order_by(ChronicIssueReport.created_at.desc())
        .all()
    )
