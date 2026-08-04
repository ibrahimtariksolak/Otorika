"""Araç modeli — sistemin merkezi varlığı, diğer tüm modüller buna bağlanır."""
import uuid

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Vehicle(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "vehicles"

    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )

    plate: Mapped[str | None] = mapped_column(String(20), index=True, nullable=True)
    vin: Mapped[str | None] = mapped_column(String(32), unique=True, index=True, nullable=True)

    brand: Mapped[str] = mapped_column(String(100), nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    engine_code: Mapped[str | None] = mapped_column(String(50), index=True, nullable=True)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    mileage_km: Mapped[int] = mapped_column(Integer, default=0)

    owner: Mapped["User"] = relationship(back_populates="vehicles")
    health_passport: Mapped["HealthPassport"] = relationship(
        back_populates="vehicle", uselist=False, cascade="all, delete-orphan"
    )
    diagnosis_requests: Mapped[list["DiagnosisRequest"]] = relationship(
        back_populates="vehicle", cascade="all, delete-orphan"
    )
    maintenance_records: Mapped[list["MaintenanceRecord"]] = relationship(
        back_populates="vehicle", cascade="all, delete-orphan"
    )
