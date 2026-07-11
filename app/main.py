"""
OtoIQ API — giriş noktası.

Modüler monolith: her modül (vehicles, diagnosis, chronic_issues, valuation,
health_passport) kendi router'ını app/api/v1 altında tanımlar, burada toplanır.
İleride her modül ayrı bir servise (mikroservis) çıkarılabilecek şekilde
sınırları net tutulmuştur (bkz. proje spesifikasyonu, "Mimari not").
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import chronic_issues, diagnosis, health_passport, valuation, vehicles
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Araç arıza teşhisi, kronik arıza istihbaratı ve ikinci el değerleme platformu API'si.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.environment == "development" else [],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(vehicles.router, prefix=settings.api_v1_prefix)
app.include_router(diagnosis.router, prefix=settings.api_v1_prefix)
app.include_router(chronic_issues.router, prefix=settings.api_v1_prefix)
app.include_router(valuation.router, prefix=settings.api_v1_prefix)
app.include_router(health_passport.router, prefix=settings.api_v1_prefix)


@app.get("/health", tags=["system"])
def health_check() -> dict:
    return {"status": "ok", "service": settings.app_name}
