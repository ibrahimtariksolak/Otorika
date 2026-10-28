"""
Otorika API — giriş noktası.

Modüler monolith: her modül (vehicles, diagnosis, chronic_issues,
health_passport) kendi router'ını app/api/v1 altında tanımlar, burada toplanır.
İleride her modül ayrı bir servise (mikroservis) çıkarılabilecek şekilde
sınırları net tutulmuştur (bkz. proje spesifikasyonu, "Mimari not").

Değerleme (valuation) modülü kaldırıldı — bkz. alembic 0009. Kısaca: uçları
kimlik doğrulaması istemiyordu, `predict_price` marka/modeli hiç kullanmayıp
her araca aynı tabanı veriyordu ve `risk_score` projenin "puan verilmiyor"
ilkesini ihlal ediyordu.
"""
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import (
    admin,
    auth,
    chronic_issues,
    diagnosis,
    dtc,
    health_passport,
    issue_confirmations,
    issue_reports,
    maintenance,
    news,
    vehicle_report,
    vehicles,
)
from app.core.config import get_settings

logger = logging.getLogger("otorika")
settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Araç arıza teşhisi, kronik arıza istihbaratı ve ikinci el değerleme platformu API'si.",
)

app.add_middleware(
    CORSMiddleware,
    # CORS_ORIGINS ortam değişkeniyle kontrol edilir (bkz. app/core/config.py).
    # Varsayılan "*" -- üretime alırken bunu gerçek frontend domain'inize
    # (ör. "https://otorika.vercel.app") ayarlamanız önerilir.
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix=settings.api_v1_prefix)
app.include_router(vehicles.router, prefix=settings.api_v1_prefix)
app.include_router(diagnosis.router, prefix=settings.api_v1_prefix)
app.include_router(chronic_issues.router, prefix=settings.api_v1_prefix)
app.include_router(issue_reports.router, prefix=settings.api_v1_prefix)
app.include_router(issue_confirmations.router, prefix=settings.api_v1_prefix)
app.include_router(dtc.router, prefix=settings.api_v1_prefix)
app.include_router(admin.router, prefix=settings.api_v1_prefix)
app.include_router(vehicle_report.router, prefix=settings.api_v1_prefix)
app.include_router(maintenance.router, prefix=settings.api_v1_prefix)
app.include_router(health_passport.router, prefix=settings.api_v1_prefix)
app.include_router(news.router, prefix=settings.api_v1_prefix)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Beklenmeyen (kodda öngörülmemiş) hataları temiz bir JSON yanıta çevirir.
    Öngörülen hatalar (ör. LLM bağlantı sorunu) zaten ilgili serviste
    yakalanıp anlamlı bir duruma (FAILED) çevriliyor; bu handler yalnızca
    kalan "beklenmedik" durumlar için bir güvenlik ağıdır -- kullanıcıya
    stack trace sızdırmaz, sunucu tarafında loglar.
    """
    logger.exception("Beklenmeyen hata: %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Sunucuda beklenmeyen bir hata oluştu. Lütfen daha sonra tekrar deneyin."},
    )


@app.get("/health", tags=["system"])
def health_check() -> dict:
    return {"status": "ok", "service": settings.app_name}
