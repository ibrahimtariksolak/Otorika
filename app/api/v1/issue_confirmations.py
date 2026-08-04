"""
"Ben de yaşadım" onay uç noktaları.

Soğuk başlangıç problemini kırmak için tasarlandı: boş bir forma arıza metni
yazmak yüksek sürtünmeli bir istektir, mevcut bir kayda tek dokunuşla oy
vermek düşük. Bu yüzden topluluk katmanının ilk adımı serbest metin bildirimi
değil, bu akıştır.
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_current_user_optional
from app.db.session import get_db
from app.models.chronic_issue import ChronicIssue
from app.models.issue_confirmation import ConfirmationVote, IssueConfirmation
from app.models.user import User
from app.schemas.issue_confirmation import (
    ConfirmationStats,
    IssueConfirmationCreate,
)

router = APIRouter(prefix="/chronic-issues/{issue_id}/confirmations", tags=["chronic-issues"])


def _stats(db: Session, issue_id: uuid.UUID, user: User | None) -> ConfirmationStats:
    """
    Bir kaydın oy özetini tek sorguda hesaplar.

    İki ayrı COUNT sorgusu yerine koşullu toplama (CASE WHEN) kullanılıyor;
    kayıt listesinde her satır için çağrıldığında fark ediliyor.
    """
    row = (
        db.query(
            func.count(IssueConfirmation.id),
            func.coalesce(
                func.sum(
                    case(
                        (IssueConfirmation.vote == ConfirmationVote.EXPERIENCED, 1),
                        else_=0,
                    )
                ),
                0,
            ),
        )
        .filter(IssueConfirmation.chronic_issue_id == issue_id)
        .one()
    )
    total, experienced = int(row[0] or 0), int(row[1] or 0)

    my_vote = None
    if user is not None:
        existing = (
            db.query(IssueConfirmation)
            .filter(
                IssueConfirmation.chronic_issue_id == issue_id,
                IssueConfirmation.user_id == user.id,
            )
            .first()
        )
        my_vote = existing.vote.value if existing else None

    return ConfirmationStats(
        chronic_issue_id=issue_id,
        experienced_count=experienced,
        not_experienced_count=total - experienced,
        my_vote=my_vote,
    )


@router.get("", response_model=ConfirmationStats)
def get_confirmations(
    issue_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
) -> ConfirmationStats:
    """Oy özetini döner. Hesap gerektirmez; giriş varsa kendi oyu da gelir."""
    if db.get(ChronicIssue, issue_id) is None:
        raise HTTPException(status_code=404, detail="Kronik arıza kaydı bulunamadı")
    return _stats(db, issue_id, current_user)


@router.put("", response_model=ConfirmationStats)
def set_confirmation(
    issue_id: uuid.UUID,
    payload: IssueConfirmationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ConfirmationStats:
    """
    Oy verir ya da mevcut oyu günceller.

    POST değil PUT: aynı kullanıcının aynı kayda oyu tekil olduğu için işlem
    idempotent -- iki kez çağrılması iki oy üretmez, aynı sonucu verir.
    """
    if db.get(ChronicIssue, issue_id) is None:
        raise HTTPException(status_code=404, detail="Kronik arıza kaydı bulunamadı")

    existing = (
        db.query(IssueConfirmation)
        .filter(
            IssueConfirmation.chronic_issue_id == issue_id,
            IssueConfirmation.user_id == current_user.id,
        )
        .first()
    )

    if existing is not None:
        existing.vote = payload.vote
        db.add(existing)
    else:
        db.add(
            IssueConfirmation(
                chronic_issue_id=issue_id,
                user_id=current_user.id,
                vote=payload.vote,
            )
        )

    db.commit()
    return _stats(db, issue_id, current_user)


@router.delete("", status_code=204)
def remove_confirmation(
    issue_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Oyu geri çeker. Oy yoksa da 204 döner (idempotent)."""
    db.query(IssueConfirmation).filter(
        IssueConfirmation.chronic_issue_id == issue_id,
        IssueConfirmation.user_id == current_user.id,
    ).delete(synchronize_session=False)
    db.commit()
    return Response(status_code=204)
