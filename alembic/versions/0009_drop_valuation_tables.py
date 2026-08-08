"""degerleme modulunu kaldir: listings + valuation_reports

Revision ID: 0009
Revises: 0008
Create Date: 2026-08-08

NEDEN

Degerleme modulu (`app/api/v1/valuation.py`, `valuation_service.py`,
`schemas/valuation.py`, `models/valuation.py`) hicbir arayuze bagli
degildi -- frontend, mobile ve testlerde tek referansi yoktu. Ama olu kod
degildi: router `main.py`'de KAYITLIYDI, yani uclar canliydi. Uc ayri
sorun vardi:

1. Her iki uc da kimlik dogrulamasi istemiyordu. Projedeki diger tum
   yazma uclari `get_current_user` kullanirken bunlar yalnizca `get_db`
   aliyordu; herkes sinirsiz kayit yazabilirdi.

2. `predict_price` uydurma bir sayi donuyordu. `brand` ve `model`
   parametrelerini aliyor ama HIC KULLANMIYORDU: her araca 1.000.000 TL
   taban + yil amortismani + km cezasi. Clio ile S-Serisi ayni fiyati
   aliyordu ve bu sayi `predicted_price_try` olarak disari veriliyordu.

3. `risk_score` (0-100) projenin "puan verilmiyor" ilkesinin dogrudan
   ihlaliydi -- ve 0008'de duzeltilen hatanin AYNISIYDI: skor kronik
   ariza KAYIT SAYISINDAN uretiliyordu. Kayit sayisi guvenilirligi degil
   veri kapsamini olcer. Clio'nun NHTSA'da kaydi olmadigi icin
   `risk_score = 0` yani "temiz" cikardi; Corolla ise yuksek risk. Tam
   tersi.

Tablolarin kalmasi, ayni fikrin ileride yanlislikla yeniden
kullanilmasina davetiye olurdu (0008'in gerekcesiyle ayni). Bu yuzden
kod ile birlikte semadan da dusuruluyor.

DiagnosisRequest ayni dosyada yasiyordu ama teshis modulu CANLI; sinif
`app/models/diagnosis.py`'ye tasindi. Bu bir kod tasima islemidir,
`diagnosis_requests` tablosuna DOKUNULMAZ.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0009"
down_revision: Union[str, None] = "0008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _tables() -> set[str]:
    return set(sa.inspect(op.get_bind()).get_table_names())


def upgrade() -> None:
    # TABLO VARLIGI KONTROL EDILIYOR -- 0008'deki gerekcenin aynisi:
    # alembic damgasi semadan ileri kayabiliyor ve kurtarma yolu damgayi
    # geri cekip yeniden yukseltmekten geciyor. Var olmayan tabloyu
    # dusurmeye calisan bir migration o yolu tikar.
    existing = _tables()
    # Once bagimli tablo: valuation_reports.listing_id -> listings.id
    if "valuation_reports" in existing:
        op.drop_table("valuation_reports")
    if "listings" in existing:
        op.drop_table("listings")


def downgrade() -> None:
    # Semayi geri getirir (0001'deki tanimin birebir ayni), VERIYI getirmez.
    # Tablolar bosti; dolu olsaydi bu migration zaten calistirilmamaliydi.
    op.create_table(
        "listings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "vehicle_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("vehicles.id"),
            nullable=True,
        ),
        sa.Column("brand", sa.String(100), nullable=False),
        sa.Column("model", sa.String(100), nullable=False),
        sa.Column("year", sa.Integer, nullable=False),
        sa.Column("mileage_km", sa.Integer, nullable=False),
        sa.Column("asking_price_try", sa.Numeric(12, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "valuation_reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "listing_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("listings.id"),
            nullable=False,
        ),
        sa.Column("predicted_price_try", sa.Numeric(12, 2), nullable=False),
        sa.Column("price_deviation_pct", sa.Numeric(6, 2), nullable=True),
        sa.Column("risk_score", sa.Integer, server_default="0"),
        sa.Column("chronic_issue_warning", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_valuation_reports_listing_id", "valuation_reports", ["listing_id"])
