"""
Modül B — Değerleme servisi.

predict_price(): MVP'de gerçek bir ML modeli yerine basit, açıklanabilir bir
kural tabanlı tahmin kullanır (yıl amortismanı + km düzeltmesi). Bu, gerçek
ilan verisi olmadan da uçtan uca çalışan, ama README'de net şekilde
"gerçek veriyle eğitilecek model ile değiştirilmeli" diye işaretlenmiş bir
yer tutucudur (bkz. proje spesifikasyonu, Zorluklar tablosu).

apply_chronic_issue_risk(): Modül D ile bağlantı — aracın marka/model/motoru
kronik arıza kaydına sahipse risk skorunu ve uyarı metnini üretir. Bu,
projenin "üç modül tek veri modeliyle birleşiyor" iddiasının kod karşılığı.
"""
from sqlalchemy.orm import Session

from app.models.chronic_issue import ChronicIssue
from app.services.chronic_issue_service import search_by_vehicle

# Kural tabanlı taban fiyat varsayımı (TL) — yalnızca demo amaçlı.
# Gerçek üründe marka/model bazlı bir referans fiyat tablosu veya eğitilmiş
# bir regresyon modeli (XGBoost vb.) ile değiştirilmelidir.
_BASE_PRICE_TRY = 1_000_000
_YEARLY_DEPRECIATION_RATE = 0.08
_KM_PENALTY_PER_1000 = 1500


def predict_price(brand: str, model: str, year: int, mileage_km: int, current_year: int = 2026) -> float:
    age = max(current_year - year, 0)
    depreciated = _BASE_PRICE_TRY * ((1 - _YEARLY_DEPRECIATION_RATE) ** age)
    km_penalty = (mileage_km / 1000) * _KM_PENALTY_PER_1000
    return max(depreciated - km_penalty, 50_000)


def apply_chronic_issue_risk(
    db: Session, brand: str, model: str, engine_code: str | None
) -> tuple[int, str | None]:
    """Kronik arıza veritabanına bakarak risk skoru (0-100) ve uyarı metni üretir."""
    issues: list[ChronicIssue] = search_by_vehicle(db, brand=brand, model=model, engine_code=engine_code)
    if not issues:
        return 0, None

    high_confidence_count = sum(1 for i in issues if i.confidence.value == "high")
    risk_score = min(20 + high_confidence_count * 20 + (len(issues) - high_confidence_count) * 10, 100)

    top_issue = issues[0]
    warning = (
        f"Bu motor grubunda bilinen kronik arıza kaydı var: '{top_issue.title}'. "
        f"Toplam {len(issues)} kayıtlı kronik arıza bulundu."
    )
    return risk_score, warning
