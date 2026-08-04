"""Kullanıcı modeli — araç sahibi / servis işletmesi / admin rolleri."""
import enum

from sqlalchemy import Enum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class UserRole(str, enum.Enum):
    OWNER = "owner"  # araç sahibi / alıcı
    SERVICE_PROVIDER = "service_provider"  # servis işletmesi
    ADMIN = "admin"  # moderasyon / yönetim


class User(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(
            UserRole,
            name="user_role",
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        default=UserRole.OWNER,
        nullable=False,
    )

    # "Vehicle" burada string olarak referanslanır (döngüsel import yok);
    # sınıf app/models/__init__.py merkezi olarak import edildiğinde SQLAlchemy
    # mapper registry'si üzerinden çözümlenir.
    vehicles: Mapped[list["Vehicle"]] = relationship(back_populates="owner")
    report_queries: Mapped[list["ReportQuery"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
