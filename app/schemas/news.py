"""Arac haberleri semalari. Gerekce: app/models/news.py."""
import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.news import NewsKind, NewsStatus


class NewsItemRead(BaseModel):
    """Herkese acik gorunum -- yalnizca yayinlanmis haberler."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    kind: NewsKind
    title: str
    summary: str
    body: str | None
    brand: str | None
    model: str | None
    source_name: str
    source_url: str | None
    source_date: date
    published_at: datetime | None


class NewsItemAdminRead(NewsItemRead):
    status: NewsStatus
    created_at: datetime
    updated_at: datetime


class NewsItemWrite(BaseModel):
    kind: NewsKind
    title: str = Field(..., min_length=5, max_length=160)
    # Ozet kart uzerinde okunur kalmali; uzun metin govdeye.
    summary: str = Field(..., min_length=20, max_length=600)
    body: str | None = Field(None, max_length=10_000)
    brand: str | None = Field(None, max_length=100)
    model: str | None = Field(None, max_length=100)
    source_name: str = Field(..., min_length=2, max_length=200)
    source_url: str | None = Field(None, max_length=500)
    source_date: date

    @field_validator("source_url")
    @classmethod
    def _http_only(cls, value: str | None) -> str | None:
        # Yalnizca http(s): "javascript:" gibi bir sema, yayinlanan
        # baglantiya tiklayan okuyucuda calistirilabilirdi (stored XSS).
        if value is None or not value.strip():
            return None
        value = value.strip()
        if not value.lower().startswith(("https://", "http://")):
            raise ValueError("Kaynak bağlantısı http:// ya da https:// ile başlamalı.")
        return value

    @field_validator("source_date")
    @classmethod
    def _not_in_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("Kaynak tarihi gelecekte olamaz.")
        return value

    @field_validator("brand", "model", "body")
    @classmethod
    def _blank_to_none(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None
