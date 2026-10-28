"""
Arac haberleri: herkese acik okuma + yonetici editoryal akisi.

Herkese acik uclar YALNIZCA yayinlanmis haberi gorur; taslak bir haberin
kimligi bilinse bile 404 doner (varligini sizdirmamak icin -- ayni yaklasim
araclar/teshislerde de var).

Yazma uclari `require_admin` ister. Akis: taslak -> yayinla (kim/ne zaman
kaydedilir) -> gerekirse yayindan kaldir. Yayindaki bir haber dogrudan
duzenlenemez: once yayindan kaldirilir. Aksi halde onaylanmis metin
sessizce degisir ve onay kaydi artik baska bir metni gosterir.
"""
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.news import NewsItem, NewsKind, NewsStatus
from app.models.user import User
from app.schemas.news import NewsItemAdminRead, NewsItemRead, NewsItemWrite

router = APIRouter(tags=["news"])

DEFAULT_LIMIT = 20
MAX_LIMIT = 100


# --------------------------------------------------------------------------
# Herkese acik
# --------------------------------------------------------------------------


@router.get("/news", response_model=list[NewsItemRead])
def list_news(
    kind: NewsKind | None = None,
    brand: str | None = Query(None, max_length=100),
    model: str | None = Query(None, max_length=100),
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    db: Session = Depends(get_db),
) -> list[NewsItem]:
    stmt = select(NewsItem).where(NewsItem.status == NewsStatus.PUBLISHED)
    if kind:
        stmt = stmt.where(NewsItem.kind == kind)
    if brand and brand.strip():
        stmt = stmt.where(NewsItem.brand.ilike(brand.strip()))
    if model and model.strip():
        stmt = stmt.where(NewsItem.model.ilike(model.strip()))
    stmt = stmt.order_by(NewsItem.published_at.desc()).limit(limit)
    return list(db.execute(stmt).scalars().all())


@router.get("/news/{news_id}", response_model=NewsItemRead)
def get_news(news_id: uuid.UUID, db: Session = Depends(get_db)) -> NewsItem:
    item = db.get(NewsItem, news_id)
    if item is None or item.status != NewsStatus.PUBLISHED:
        raise HTTPException(status_code=404, detail="Haber bulunamadı")
    return item


# --------------------------------------------------------------------------
# Yonetici
# --------------------------------------------------------------------------


def _get_or_404(db: Session, news_id: uuid.UUID) -> NewsItem:
    item = db.get(NewsItem, news_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Haber bulunamadı")
    return item


@router.get("/admin/news", response_model=list[NewsItemAdminRead])
def admin_list_news(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> list[NewsItem]:
    # Taslaklar once: bekleyen is gorunur olmali.
    stmt = select(NewsItem).order_by(
        (NewsItem.status == NewsStatus.PUBLISHED), NewsItem.updated_at.desc()
    )
    return list(db.execute(stmt).scalars().all())


@router.post("/admin/news", response_model=NewsItemAdminRead, status_code=201)
def admin_create_news(
    payload: NewsItemWrite,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> NewsItem:
    item = NewsItem(**payload.model_dump(), status=NewsStatus.DRAFT, created_by_id=admin.id)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/admin/news/{news_id}", response_model=NewsItemAdminRead)
def admin_update_news(
    news_id: uuid.UUID,
    payload: NewsItemWrite,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> NewsItem:
    item = _get_or_404(db, news_id)
    if item.status == NewsStatus.PUBLISHED:
        raise HTTPException(
            status_code=409,
            detail="Yayındaki haber düzenlenemez; önce yayından kaldırın.",
        )
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


@router.post("/admin/news/{news_id}/publish", response_model=NewsItemAdminRead)
def admin_publish_news(
    news_id: uuid.UUID,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> NewsItem:
    item = _get_or_404(db, news_id)
    if item.status != NewsStatus.PUBLISHED:
        item.status = NewsStatus.PUBLISHED
        item.published_by_id = admin.id
        item.published_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(item)
    return item


@router.post("/admin/news/{news_id}/unpublish", response_model=NewsItemAdminRead)
def admin_unpublish_news(
    news_id: uuid.UUID,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> NewsItem:
    item = _get_or_404(db, news_id)
    item.status = NewsStatus.DRAFT
    item.published_by_id = None
    item.published_at = None
    db.commit()
    db.refresh(item)
    return item


@router.delete("/admin/news/{news_id}", status_code=204)
def admin_delete_news(
    news_id: uuid.UUID,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> Response:
    item = _get_or_404(db, news_id)
    if item.status == NewsStatus.PUBLISHED:
        raise HTTPException(
            status_code=409,
            detail="Yayındaki haber silinemez; önce yayından kaldırın.",
        )
    db.delete(item)
    db.commit()
    return Response(status_code=204)
