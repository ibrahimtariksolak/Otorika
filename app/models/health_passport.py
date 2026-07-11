"""
Araç Sağlık Pasaportu — Modül C.

Diagnosis (A) ve Valuation (B) modüllerini birbirine bağlayan katman:
her araç için tekil bir sağlık skoru üretir, bu skor hem servis
geçmişinden hem de kronik arıza eşleşmelerinden beslenir.
"""
import uuid

from sqlalchemy import ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class HealthPassport(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "health_passports"

    vehicle_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("vehicles.id"), unique=True, nullable=False
    )

    # 0-100 arası araç sağlık skoru. Hesaplama mantığı
    # app/services/health_score_service.py içinde yer alır:
    # bakım/teşhis geçmişi + kronik arıza kayıtlarının ağırlıklı ortalaması.
    score: Mapped[int] = mapped_column(Integer, default=100)

    vehicle: Mapped["Vehicle"] = relationship(back_populates="health_passport")
