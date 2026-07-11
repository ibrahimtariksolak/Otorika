import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.valuation import Listing, ValuationReport
from app.schemas.valuation import ListingCreate, ValuationReportRead
from app.services.valuation_service import apply_chronic_issue_risk, predict_price

router = APIRouter(prefix="/valuation", tags=["valuation"])


@router.post("/listings/{listing_id}/report", response_model=ValuationReportRead, status_code=201)
def create_valuation_report(listing_id: uuid.UUID, db: Session = Depends(get_db)) -> ValuationReport:
    listing = db.get(Listing, listing_id)
    if listing is None:
        raise HTTPException(status_code=404, detail="İlan bulunamadı")

    predicted = predict_price(listing.brand, listing.model, listing.year, listing.mileage_km)
    deviation_pct = ((float(listing.asking_price_try) - predicted) / predicted) * 100

    risk_score, warning = apply_chronic_issue_risk(
        db, brand=listing.brand, model=listing.model, engine_code=None
    )

    report = ValuationReport(
        listing_id=listing.id,
        predicted_price_try=predicted,
        price_deviation_pct=deviation_pct,
        risk_score=risk_score,
        chronic_issue_warning=warning,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


@router.post("/listings", status_code=201)
def create_listing(payload: ListingCreate, db: Session = Depends(get_db)) -> dict:
    listing = Listing(**payload.model_dump())
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return {"id": listing.id}
