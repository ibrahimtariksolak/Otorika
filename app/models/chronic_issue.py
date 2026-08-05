"""
Kronik Arizalar Veritabani -- Modul D (projenin farklilasma noktasi).

ChronicIssue: marka/model/motor koduna gore bilinen, dogrulanmis kronik ariza
kayitlari. `embedding` alani pgvector ile tutulur ve diagnosis_service
icinde RAG (retrieval-augmented generation) icin benzerlik aramasinda
kullanilir: kullanicinin ariza tarifine en yakin kayitlar bulunup Claude'a
baglam olarak verilir.

ChronicIssueReport: kullanicilarin gonderdigi, henuz moderasyondan gecmemis
ham bildirimler (Faz 2 kapsami -- MVP'de tablo hazir, moderasyon akisi yok).
"""
import enum
import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, Enum, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

# Voyage AI voyage-3-lite cikti boyutu (Anthropic'in embedding icin resmi
# onerdigi saglayici -- Claude'un kendi embedding endpoint'i yok). Baska bir
# embedding modeline gecilirse bu sabit ve ilgili migration guncellenmelidir.
EMBEDDING_DIM = 512


class ChronicIssueSourceType(str, enum.Enum):
    EDITORIAL = "editorial"  # uzman/editoryel derin analiz (andcetin.com modeli)
    COMMUNITY = "community"  # kullanici katkili, moderasyondan gecmis (kronikarizalar.com modeli)
    # NHTSA (ABD Karayolu Trafik Guvenligi Idaresi) resmi sikayet veritabanindan
    # turetilmis kayitlar -- seed/nhtsa_ingest.py + seed/nhtsa_to_seed.py akisi.
    # Ayri bir tip olmasinin sebebi: bu kayitlar ABD pazari verisine dayanir ve
    # arayuzde "kaynak: NHTSA" olarak ayirt edilebilmelidir.
    NHTSA = "nhtsa"
    # Resmi/hukuki kaynak: yargi karari, bilirkisi raporu, resmi kurum
    # bildirimi. Ayri bir tip cunku bu kayitlarin epistemik statusu
    # farklidir -- editoryal arastirma bir derleyicinin kanaatidir,
    # community kullanici beyanidir; yargi karari ise bilirkisi teknik
    # tespitine dayanir ve dosya numarasiyla dogrulanabilir.
    #
    # Ayrica telif acisindan en guvenli kaynak: Turkiye'de mevzuat ve
    # yargi kararlari FSEK m.31 uyarinca telif korumasi disindadir.
    OFFICIAL = "official"


class ChronicIssueConfidence(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ChronicIssue(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "chronic_issues"

    brand: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    model: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    engine_code: Mapped[str | None] = mapped_column(String(50), index=True, nullable=True)

    year_from: Mapped[int | None] = mapped_column(Integer, nullable=True)
    year_to: Mapped[int | None] = mapped_column(Integer, nullable=True)

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    symptom: Mapped[str] = mapped_column(Text, nullable=False)
    probable_cause: Mapped[str] = mapped_column(Text, nullable=False)
    estimated_cost_min_try: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    estimated_cost_max_try: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)

    source_type: Mapped[ChronicIssueSourceType] = mapped_column(
        Enum(
            ChronicIssueSourceType,
            name="chronic_issue_source_type",
            # Postgres ENUM tipi migration'da kucuk harfli degerlerle
            # olusturuldu (editorial/community); values_callable olmadan
            # SQLAlchemy varsayilan olarak enum UYESININ ADINI (EDITORIAL)
            # yazmaya calisir ve "invalid input value" hatasi verir.
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
    )
    source_note: Mapped[str | None] = mapped_column(
        Text, nullable=True, doc="Kaynak dipnotu (or. forum, TSB, kendi arastirma)"
    )
    confidence: Mapped[ChronicIssueConfidence] = mapped_column(
        Enum(
            ChronicIssueConfidence,
            name="chronic_issue_confidence",
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        default=ChronicIssueConfidence.MEDIUM,
    )
    verification_count: Mapped[int] = mapped_column(Integer, default=0)

    # RAG icin embedding -- symptom + probable_cause metninin vektor temsili.
    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIM), nullable=True)

    reports: Mapped[list["ChronicIssueReport"]] = relationship(
        back_populates="chronic_issue", cascade="all, delete-orphan"
    )
    confirmations: Mapped[list["IssueConfirmation"]] = relationship(
        back_populates="chronic_issue", cascade="all, delete-orphan"
    )


class ChronicIssueReport(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Kullanicidan gelen ham kronik ariza bildirimi (Faz 2 -- moderasyon akisi)."""

    __tablename__ = "chronic_issue_reports"

    chronic_issue_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("chronic_issues.id"), nullable=True
    )
    reporter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )

    brand: Mapped[str] = mapped_column(String(100), nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    engine_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    mileage_km: Mapped[int | None] = mapped_column(Integer, nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    is_moderated: Mapped[bool] = mapped_column(default=False, index=True)
    is_approved: Mapped[bool] = mapped_column(default=False)
    moderator_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Denetim izi: hangi yonetici, ne zaman karar verdi. Moderasyon
    # kararlari geri donuk olarak sorgulanabilir olmali -- "bu kayit
    # neden onaylandi" sorusunun cevabi olmadan moderasyon hesap
    # verebilir degildir.
    moderated_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    moderated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    chronic_issue: Mapped["ChronicIssue | None"] = relationship(back_populates="reports")
