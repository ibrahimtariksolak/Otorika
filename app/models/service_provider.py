"""Servis eşleştirme — Modül A'nın ikinci yarısı."""
import enum
import uuid
from datetime import datetime

from sqlalchemy import Enum, Float, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ServiceProvider(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "service_providers"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    address: Mapped[str | None] = mapped_column(String(500), nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    specialty: Mapped[str | None] = mapped_column(
        String(255), nullable=True, doc="ör. 'Alman marka uzmanı', 'Genel bakım'"
    )
    rating: Mapped[float] = mapped_column(Float, default=0.0)

    appointments: Mapped[list["Appointment"]] = relationship(back_populates="service_provider")


class AppointmentStatus(str, enum.Enum):
    REQUESTED = "requested"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Appointment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "appointments"

    diagnosis_request_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("diagnosis_requests.id"), nullable=True
    )
    service_provider_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("service_providers.id"), nullable=False
    )
    requested_at: Mapped[datetime | None] = mapped_column(nullable=True)
    status: Mapped[AppointmentStatus] = mapped_column(
        Enum(
            AppointmentStatus,
            name="appointment_status",
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        default=AppointmentStatus.REQUESTED,
    )

    service_provider: Mapped["ServiceProvider"] = relationship(back_populates="appointments")
