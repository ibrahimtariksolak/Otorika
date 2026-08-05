"""
Bakim/gider takibi ve sorgulama gecmisi modelleri.

Iki tablo da "kullaniciyi geri getiren" katmana ait:

MaintenanceRecord: aracin bakim gunlugu. Tesis tek seferliktir, bakim kaydi
sureklidir -- uygulamaya tekrar donmenin asil sebebi bu. Ayrica saglik
pasaportu skorunu anlamli kilar (su an skor yalnizca teshis gecmisinden
hesaplaniyor) ve satarken "tam bakim gecmisi" ciktisi uretilebilir.

ReportQuery: kullanicinin baktigi her aracin satin alma oncesi rapor ozeti.
Ikinci el ararken 10 ilana bakan biri icin dogrudan degerli; ayrica
uygulamayi "tek kullanimlik arac"tan kayit tutan bir platforma cevirir.
"""
import enum
import uuid
from datetime import date

from sqlalchemy import Date, Enum, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class MaintenanceType(str, enum.Enum):
    """
    Bakim turu. Kategoriler kronik ariza kategorileriyle (issue_category.py)
    bilincli olarak ortusuyor -- ileride "bu araca sanziman bakimi yapilmis mi"
    sorusunu kronik ariza kaydiyla eslestirebilmek icin.
    """

    PERIODIC = "periodic"  # periyodik bakim (yag, filtre)
    ENGINE = "engine"  # motor onarimi
    TRANSMISSION = "transmission"  # sanziman/debriyaj
    BRAKES = "brakes"  # fren
    SUSPENSION = "suspension"  # suspansiyon/yuruyen aksam
    ELECTRICAL = "electrical"  # elektrik/elektronik
    TIRES = "tires"  # lastik
    INSPECTION = "inspection"  # muayene
    INSURANCE = "insurance"  # sigorta/kasko
    OTHER = "other"


class MaintenanceRecord(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "maintenance_records"

    vehicle_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("vehicles.id"), nullable=False, index=True
    )

    type: Mapped[MaintenanceType] = mapped_column(
        Enum(
            MaintenanceType,
            name="maintenance_type",
            # Postgres ENUM'u kucuk harfli degerlerle olusturuluyor;
            # values_callable olmadan SQLAlchemy uye ADINI (PERIODIC) yazmaya
            # calisir ve "invalid input value" hatasi verir. Ayni tuzak
            # chronic_issue.py'de de var, bkz. oradaki not.
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
        default=MaintenanceType.PERIODIC,
    )

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    performed_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    mileage_km: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cost_try: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    service_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    vehicle: Mapped["Vehicle"] = relationship(back_populates="maintenance_records")


class ReportQuery(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Bir satin alma oncesi rapor sorgusunun ozeti.

    Raporun kendisi saklanmaz -- deterministik uretildigi icin ayni girdiyle
    her zaman yeniden uretilebilir. Yalnizca girdi ve ozet sonuc tutulur;
    bu hem yeri az kaplar hem de veritabani buyudukce eski sorgunun guncel
    veriyle yeniden hesaplanmasini saglar.
    """

    __tablename__ = "report_queries"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )

    brand: Mapped[str] = mapped_column(String(100), nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    engine_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    mileage_km: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Ozet sonuc -- liste ekraninda raporu yeniden hesaplamadan gostermek icin.
    #
    # Eskiden burada overall_score ve verdict tutuluyordu. Ikisi de
    # kaldirildi: sikayet sayisindan uretilen skor, guvenilirligi degil
    # satis hacmini olcuyordu (bkz. vehicle_report_service basligi).
    # Yerine OLGUSAL iki sayi: kac kayit ve kaci guvenlik kategorisinde.
    issue_count: Mapped[int] = mapped_column(Integer, default=0)
    safety_critical_count: Mapped[int] = mapped_column(Integer, default=0)

    user: Mapped["User"] = relationship(back_populates="report_queries")
