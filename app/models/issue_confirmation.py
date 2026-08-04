"""
"Ben de yasadim" onay akisi.

Neden bu tablo var: kronik ariza veritabaninin soguk baslangic problemi var --
kullanici yoksa veri yok, veri yoksa kullanici yok. Bos bir forma ariza metni
yazdirmak yuksek surtunmeli bir istektir; mevcut bir kayda "ben de yasadim /
yasamadim" demek ise tek dokunusluktur ve pratikte kat kat daha cok katilim
alir.

Tasarim kararlari:

1. Kullanici basina TEK oy (unique constraint). Bir kullanici ayni kayda
   tekrar oy veremez; fikrini degistirirse mevcut oyu guncellenir. Bu olmadan
   verification_count tek kisi tarafindan sisirilebilirdi.

2. Oylar chronic_issues.verification_count'a DOGRUDAN yazilmaz; ayri tutulur
   ve okuma sirasinda toplanir. Sebep: verification_count alani NHTSA'dan
   gelen sikayet sayisini tasiyor (kaynak veri), kullanici oylari ise ayri
   bir sinyal. Ikisini ayni sayaca karistirmak, "bu sayi nereden geliyor"
   sorusunu cevaplanamaz hale getirirdi.

3. Olumsuz oy (yasamadim) da saklanir. Yalnizca olumlu oy toplamak, bir
   kaydin aslinda yaygin OLMADIGI bilgisini kaybetmek demekti -- bu bilgi
   alici icin en az digeri kadar degerli.
"""
import enum
import uuid

from sqlalchemy import Enum, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ConfirmationVote(str, enum.Enum):
    EXPERIENCED = "experienced"  # ben de yasadim
    NOT_EXPERIENCED = "not_experienced"  # ayni araci kullandim, yasamadim


class IssueConfirmation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "issue_confirmations"
    __table_args__ = (
        # Kullanici basina tek oy -- verification sayisinin tek kisi
        # tarafindan sisirilmesini veritabani seviyesinde engeller.
        UniqueConstraint("chronic_issue_id", "user_id", name="uq_issue_confirmation_user"),
    )

    chronic_issue_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("chronic_issues.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    vote: Mapped[ConfirmationVote] = mapped_column(
        Enum(
            ConfirmationVote,
            name="confirmation_vote",
            # Postgres ENUM'u kucuk harfli degerlerle olusturuluyor;
            # values_callable olmadan SQLAlchemy uye ADINI yazmaya calisir.
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
    )

    chronic_issue: Mapped["ChronicIssue"] = relationship(back_populates="confirmations")
