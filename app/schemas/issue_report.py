"""
Kullanıcı arıza bildirimi (crowdsource) şemaları.

Akış: kullanıcı bir arıza bildirir -> kayıt `is_moderated=False` olarak
beklemeye alınır -> bir moderatör onaylarsa kronik arıza veritabanına
geçirilebilir. Onaylanmamış bildirimler arama sonuçlarında GÖRÜNMEZ; bu,
veritabanının doğrulanmış veri iddiasını korur.
"""
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class IssueReportCreate(BaseModel):
    brand: str = Field(..., min_length=1, max_length=100, description="ör. Peugeot")
    model: str = Field(..., min_length=1, max_length=100, description="ör. 308")
    engine_code: str | None = Field(None, max_length=50, description="ör. 1.2 PureTech")
    year: int | None = Field(None, ge=1950, le=2100, description="Araç model yılı")
    mileage_km: int | None = Field(None, ge=0, le=3_000_000)
    title: str | None = Field(
        None,
        max_length=255,
        description="Kısa başlık, ör. 'Zincir gerdirme sesi'. Boş bırakılabilir.",
    )
    description: str = Field(
        ...,
        min_length=20,
        max_length=5000,
        description="Arızanın ayrıntılı tarifi. Anlamlı bir kayıt için en az 20 karakter.",
    )


class IssueReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    brand: str
    model: str
    engine_code: str | None
    year: int | None
    mileage_km: int | None
    title: str | None
    description: str
    is_moderated: bool
    is_approved: bool
    created_at: datetime
