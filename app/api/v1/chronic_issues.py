"""
Modül D — Kronik Arızalar Veritabanı için doğrudan erişim uç noktaları.

/chronic-issues/search: marka/model bazlı düz filtre araması (kroniksorunlar
sayfası, "1.2 PureTech ara" gibi kullanım senaryosu).
/chronic-issues/similar: serbest metin tarifine göre semantik (embedding)
arama — diagnosis_service'in kullandığı aynı mantık, burada bağımsız olarak
da dışarıya açılır (ör. "böyle bir arızam var, benzer var mı" sorgusu için).
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import distinct, func
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.chronic_issue import ChronicIssue
from app.schemas.chronic_issue import ChronicIssueRead, ChronicIssueSearchResult
from app.services.chronic_issue_service import (
    DEFAULT_SEARCH_LIMIT,
    MAX_SEARCH_LIMIT,
    find_similar_issues,
    search_by_vehicle,
)
from app.services.embedding_service import semantic_search_available

router = APIRouter(prefix="/chronic-issues", tags=["chronic-issues"])


class DatabaseStats(BaseModel):
    """Veritabanının güncel büyüklüğü."""

    issue_count: int
    brand_count: int
    model_count: int


@router.get("/stats", response_model=DatabaseStats)
def stats(db: Session = Depends(get_db)) -> DatabaseStats:
    """
    Ana sayfadaki "N kayıt · M marka" rozeti için.

    Sayılar CANLI hesaplanır. Eskiden arayüzde sabit yazılıydı ("285
    kronik arıza kaydı · 30 marka") ve veri yüklendikçe sessizce
    yanlışlaştı -- NHTSA hattından sonra gerçek sayı 9.000'i aştığı hâlde
    ekranda hâlâ 285 yazıyordu. Ürünün ana sayfasında yanlış bir sayı,
    "her iddianın arkasında bir kayıt var" iddiasına gölge düşürür.
    """
    row = db.query(
        func.count(ChronicIssue.id),
        func.count(distinct(ChronicIssue.brand)),
        func.count(distinct(func.concat(ChronicIssue.brand, "|", ChronicIssue.model))),
    ).one()
    return DatabaseStats(
        issue_count=row[0] or 0,
        brand_count=row[1] or 0,
        model_count=row[2] or 0,
    )


@router.get("/search", response_model=list[ChronicIssueRead])
def search(
    brand: str = Query(..., description="ör. Peugeot"),
    model: str = Query(..., description="ör. 308"),
    engine_code: str | None = Query(None, description="ör. 1.2 PureTech"),
    limit: int = Query(
        DEFAULT_SEARCH_LIMIT,
        ge=1,
        le=MAX_SEARCH_LIMIT,
        description="Dönecek en fazla kayıt sayısı (en çok doğrulanmış olanlar önce)",
    ),
    db: Session = Depends(get_db),
) -> list:
    return search_by_vehicle(
        db, brand=brand, model=model, engine_code=engine_code, limit=limit
    )


@router.get("/similar", response_model=list[ChronicIssueSearchResult])
def similar(
    description: str = Query(..., description="Arıza belirtisinin serbest metin tarifi"),
    brand: str | None = None,
    model: str | None = None,
    engine_code: str | None = None,
    db: Session = Depends(get_db),
) -> list[dict]:
    # Anlamsal arama yapilandirilmamissa SESSIZCE bos donmek yanlis olur:
    # kullanici "kayit yok" sanip veritabanini eksik zanneder. Oysa sorun
    # veride degil, kurulumda.
    if not semantic_search_available():
        raise HTTPException(
            status_code=503,
            detail=(
                "Anlamsal arama şu an kullanılamıyor (embedding sağlayıcısı "
                "yapılandırılmamış). Marka/model ile aramayı deneyebilirsiniz."
            ),
        )

    matches = find_similar_issues(
        db, query_text=description, brand=brand, model=model, engine_code=engine_code
    )
    return [{"issue": issue, "similarity": similarity} for issue, similarity in matches]
