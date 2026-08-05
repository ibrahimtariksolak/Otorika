"""
Modül D — Kronik Arızalar Veritabanı için doğrudan erişim uç noktaları.

/chronic-issues/search: marka/model bazlı düz filtre araması (kroniksorunlar
sayfası, "1.2 PureTech ara" gibi kullanım senaryosu).
/chronic-issues/similar: serbest metin tarifine göre semantik (embedding)
arama — diagnosis_service'in kullandığı aynı mantık, burada bağımsız olarak
da dışarıya açılır (ör. "böyle bir arızam var, benzer var mı" sorgusu için).
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.chronic_issue import ChronicIssueRead, ChronicIssueSearchResult
from app.services.chronic_issue_service import (
    DEFAULT_SEARCH_LIMIT,
    MAX_SEARCH_LIMIT,
    find_similar_issues,
    search_by_vehicle,
)

router = APIRouter(prefix="/chronic-issues", tags=["chronic-issues"])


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
    matches = find_similar_issues(
        db, query_text=description, brand=brand, model=model, engine_code=engine_code
    )
    return [{"issue": issue, "similarity": similarity} for issue, similarity in matches]
