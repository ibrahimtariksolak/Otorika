"""
OBD-II arıza kodu (DTC) sorgulama uç noktası.

Hesap gerektirmez. LLM çağrısı yoktur -- kod yapısı SAE J2012 ile
standartlaştırılmış olduğundan çözümleme tamamen deterministiktir
(bkz. app/services/dtc_service.py).

Araç bilgisi de verilirse, kodun anlamı kronik arıza veritabanında semantik
arama sorgusuna çevrilir ve eşleşen kayıtlar da döner -- yani "P0299"
girdisi doğrudan "bu araçta bu kodla ilgili bilinen kronik arıza var mı"
sorusunun cevabına bağlanır.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.dtc import DtcLookupResult
from app.schemas.chronic_issue import ChronicIssueSearchResult
from app.services.chronic_issue_service import find_similar_issues
from app.services.dtc_service import lookup, search_query_for

router = APIRouter(prefix="/dtc", tags=["dtc"])


@router.get("/{code}", response_model=DtcLookupResult)
def lookup_dtc(
    code: str,
    brand: str | None = Query(None, description="Verilirse kronik arıza eşleşmesi de aranır"),
    model: str | None = Query(None),
    engine_code: str | None = Query(None),
    db: Session = Depends(get_db),
) -> DtcLookupResult:
    info = lookup(code)
    if info is None:
        raise HTTPException(
            status_code=422,
            detail=(
                "Geçersiz arıza kodu. Kod P/B/C/U harfiyle başlamalı ve 4 karakter "
                "içermelidir (ör. P0299, U0100)."
            ),
        )

    related: list[dict] = []
    # Marka/model verildiyse kodu semantik arama sorgusuna çevirip eşleşen
    # kronik arıza kayıtlarını da getiriyoruz. Bilinmeyen kodlarda arama
    # yapılmaz -- yapısal açıklama metni anlamlı bir embedding üretmez.
    if brand and info.is_known:
        matches = find_similar_issues(
            db,
            query_text=search_query_for(info),
            brand=brand,
            model=model,
            engine_code=engine_code,
            top_k=3,
        )
        related = [{"issue": issue, "similarity": similarity} for issue, similarity in matches]

    return DtcLookupResult(
        **info.__dict__,
        related_issues=[ChronicIssueSearchResult(**item) for item in related],
    )
