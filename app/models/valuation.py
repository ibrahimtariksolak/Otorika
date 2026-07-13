"""
Modül A (teşhis) ve Modül B (değerleme) modelleri.

DiagnosisRequest kronik arıza eşleşmesini (matched_chronic_issue_id) doğrudan
üzerinde taşır — bu, "AI teşhisi kronik arıza veritabanına dayandı mı"
sorusunu veritabanı seviyesinde izlenebilir kılar.
"""
import enum
import uuid

from sqlalchemy import Enum, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class DiagnosisInputType(str, enum.Enum):
    TEXT = "text"
    AUDIO = "audio"  # Faz 2
    IMAGE = "image"  # Faz 2


class DiagnosisStatus(str, enum.Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


class DiagnosisRequest(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "diagnosis_requests"

    vehicle_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("vehicles.id"), nullable=False, index=True
    )

    input_type: Mapped[DiagnosisInputType] = mapped_column(
        Enum(
            DiagnosisInputType,
            name="diagnosis_input_type",
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        default=DiagnosisInputType.TEXT,
    )
    user_description: Mapped[str] = mapped_column(Text, nullable=False)

    # RAG ile eşleşen kronik arıza kaydı (varsa) — teşhisin dayanağını izlenebilir kılar.
    matched_chronic_issue_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("chronic_issues.id"), nullable=True
    )

    llm_diagnosis: Mapped[str | None] = mapped_column(Text, nullable=True)
    llm_raw_response: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    estimated_cost_min_try: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    estimated_cost_max_try: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    urgency_level: Mapped[str | None] = mapped_column(String(50), nullable=True)

    status: Mapped[DiagnosisStatus] = mapped_column(
        Enum(
            DiagnosisStatus,
            name="diagnosis_status",
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        default=DiagnosisStatus.PENDING,
    )

    vehicle: Mapped["Vehicle"] = relationship(back_populates="diagnosis_requests")
    # Salt-okunur: matched_chronic_issue_id zaten bir FK, burada eslesen kaydin
    # tam detayini (baslik/belirti/maliyet) tek sorguda donebilmek icin ayrica
    # bir iliski taniyoruz. back_populates yok -- ChronicIssue tarafinda buna
    # karsilik gelen bir koleksiyon tutmaya gerek yok.
    matched_chronic_issue: Mapped["ChronicIssue | None"] = relationship(
        foreign_keys=[matched_chronic_issue_id], viewonly=True
    )

    @property
    def confidence(self) -> str | None:
        """llm_raw_response icinde saklanan, ayri kolon olmayan alanlar icin
        kucuk bir kolaylik -- API semasinin ek migration gerektirmeden
        zenginlestirilmesini saglar."""
        if self.llm_raw_response:
            return self.llm_raw_response.get("confidence")
        return None

    @property
    def probable_causes(self) -> list[str] | None:
        if self.llm_raw_response:
            return self.llm_raw_response.get("probable_causes")
        return None

    @property
    def based_on_known_chronic_issue(self) -> bool | None:
        if self.llm_raw_response:
            return self.llm_raw_response.get("based_on_known_chronic_issue")
        return None


class Listing(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """İkinci el satış ilanı — değerleme modülünün girdisi."""

    __tablename__ = "listings"

    vehicle_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("vehicles.id"), nullable=True
    )
    brand: Mapped[str] = mapped_column(String(100), nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    mileage_km: Mapped[int] = mapped_column(Integer, nullable=False)
    asking_price_try: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)

    valuation_reports: Mapped[list["ValuationReport"]] = relationship(back_populates="listing")


class ValuationReport(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    ML fiyat tahmini + kronik arıza tabanlı risk skoru çıktısı.
    predicted_price ve risk_score, valuation_service içinde hesaplanır.
    """

    __tablename__ = "valuation_reports"

    listing_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("listings.id"), nullable=False, index=True
    )
    predicted_price_try: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    price_deviation_pct: Mapped[float | None] = mapped_column(
        Numeric(6, 2), nullable=True, doc="İlan fiyatının tahmine göre sapma yüzdesi"
    )
    risk_score: Mapped[int] = mapped_column(
        Integer, default=0, doc="0 (düşük risk) - 100 (yüksek risk)"
    )
    chronic_issue_warning: Mapped[str | None] = mapped_column(
        Text, nullable=True, doc="Bu marka/model/motor için bilinen kronik arıza uyarısı"
    )

    listing: Mapped["Listing"] = relationship(back_populates="valuation_reports")
