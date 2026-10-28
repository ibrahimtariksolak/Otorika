"""
Arac haberleri -- editoryal, salt okunur icerik.

NEDEN EDITORYAL (OTOMATIK DEGIL)

Geri cagirma icin once NHTSA recall API'si bagimsiz bir ozellik olarak
denendi ve kaldirildi: yalnizca ABD'de satilan araclari kapsiyor, Clio/Egea/
Octavia icin bos donuyordu. Turkiye tarafi olculdu: Ticaret Bakanligi'nin
GUBIS portalinda "Otomotiv" kategorisi var ama arac kaydi yok; Sanayi
Bakanligi'nin gonullu geri cagirma servisi e-Devlet girisiyle sase
numarasina gore KISISEL sorgu, toplu liste degil. Yani toplu cekilebilecek
resmi bir kaynak yok. Haberler (recall dahil) ureticinin Turkiye duyurusu,
basin kiti ya da guvenilir bir yayin kaynak gosterilerek elle girilir ve
yayin oncesi bir yonetici onaylar (CLAUDE.md acik is 5).

KAYNAK + TARIH ZORUNLU

Sema seviyesinde: `source_name` ve `source_date` nullable degil. Fiyat ve
kampanya rakamlari zamanla gecerliligini yitirir; tarihsiz bir rakam,
olcum tarihi bilinmeyen bir olcum kadar yaniltici.

YORUM/BEGENI YOK -- bilincli. O kapi forumun geri gelmesi demektir
(bkz. CLAUDE.md "Reddedilen fikirler").
"""
import enum
import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Enum, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class NewsKind(str, enum.Enum):
    RECALL = "recall"    # geri cagirma duyurusu
    LAUNCH = "launch"    # lansman / yeni model
    PRICE = "price"      # fiyat / kampanya -- en hizli eskiyen tur


class NewsStatus(str, enum.Enum):
    DRAFT = "draft"
    PUBLISHED = "published"


def _enum(enum_cls, name: str):
    return Enum(
        enum_cls,
        name=name,
        values_callable=lambda cls: [e.value for e in cls],
    )


class NewsItem(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "news_items"

    kind: Mapped[NewsKind] = mapped_column(_enum(NewsKind, "news_kind"), nullable=False)
    status: Mapped[NewsStatus] = mapped_column(
        _enum(NewsStatus, "news_status"), nullable=False, default=NewsStatus.DRAFT
    )

    title: Mapped[str] = mapped_column(String(160), nullable=False)
    # Kendi cumlelerimizle ozet. Ureticinin pazarlama metni birebir
    # kopyalanmaz: olgular telif disi, anlatim degil.
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    body: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Haberin ilgili oldugu arac (varsa). Garajdaki bir modelle ilgili
    # geri cagirma bildirimi (mobil, ileride) bu alanlari eslestirir.
    brand: Mapped[str | None] = mapped_column(String(100), index=True, nullable=True)
    model: Mapped[str | None] = mapped_column(String(100), index=True, nullable=True)

    source_name: Mapped[str] = mapped_column(String(200), nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # Kaynagin bilgiyi yayinladigi tarih -- bizim yayin tarihimiz degil.
    source_date: Mapped[date] = mapped_column(Date, nullable=False)

    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    # Denetim izi: kim, ne zaman yayina aldi.
    published_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    __table_args__ = (
        # Herkese acik liste: yalnizca yayinlananlar, en yeni once.
        Index("ix_news_items_public", "status", "published_at"),
    )
