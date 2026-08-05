"""muayene istatistikleri tablosu

Revision ID: 0006
Revises: 0005
Create Date: 2026-08-05

Istatistiksel guvenilirlik verisi (UK MOT gibi zorunlu muayene kayitlari)
icin ayri tablo.

Neden chronic_issues'a kolon eklemedik: ChronicIssue anlatisal bir iddiadir
(baslik, belirti, olasi neden, maliyet); InspectionStat ise bir olcumdur
(pay, payda, oran, baseline). Ayni tabloya konsalardi kayitlarin yarisi
bos kolonlarla dolardi ve skorlama iki farkli anlami tek formulle islemek
zorunda kalirdi. Ayrintili gerekce: app/models/inspection_stat.py
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0006"
down_revision: Union[str, None] = "0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspection_source_type = postgresql.ENUM(
        "uk_mot", name="inspection_source_type", create_type=False
    )
    inspection_source_type.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "inspection_stats",
        # UUID'yi uygulama uretir (UUIDPrimaryKeyMixin), veritabani degil --
        # mevcut tablolarla ayni desen. gen_random_uuid() server_default'u
        # pgcrypto/PG13+ bagimliligi getirirdi ve tutarsiz olurdu.
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("brand", sa.String(100), nullable=False),
        sa.Column("model", sa.String(100), nullable=False),
        sa.Column("engine_code", sa.String(50), nullable=True),
        sa.Column("year_from", sa.Integer(), nullable=True),
        sa.Column("year_to", sa.Integer(), nullable=True),
        sa.Column("category", sa.String(30), nullable=False),
        sa.Column("component_label", sa.String(255), nullable=False),
        sa.Column("vehicle_age_years", sa.Integer(), nullable=False),
        sa.Column("test_count", sa.Integer(), nullable=False),
        sa.Column("failure_count", sa.Integer(), nullable=False),
        sa.Column("failure_rate", sa.Numeric(6, 4), nullable=False),
        # Baseline nullable DEGIL: baseline'siz bir oran yayinlamak
        # kullaniciyi yanlis yonlendirir. Sema seviyesinde zorunlu tutuyoruz
        # ki hat onu hesaplamayi "sonra ekleriz" diye atlayamasin.
        sa.Column("baseline_rate", sa.Numeric(6, 4), nullable=False),
        sa.Column("source_type", inspection_source_type, nullable=False),
        # Lisans atfi da zorunlu: OGL v3.0 atfi sart kosuyor ve veri disari
        # aktarildiginda atfin kayitla birlikte gitmesi gerekiyor.
        sa.Column("source_note", sa.Text(), nullable=False),
        sa.Column("data_year", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    op.create_index("ix_inspection_stats_brand", "inspection_stats", ["brand"])
    op.create_index("ix_inspection_stats_model", "inspection_stats", ["model"])
    op.create_index("ix_inspection_stats_engine_code", "inspection_stats", ["engine_code"])
    op.create_index("ix_inspection_stats_category", "inspection_stats", ["category"])
    op.create_index(
        "ix_inspection_stats_vehicle_age_years", "inspection_stats", ["vehicle_age_years"]
    )
    op.create_index("ix_inspection_stats_data_year", "inspection_stats", ["data_year"])
    # Rapor sorgusu marka+model ile baslar, sonra yasa gore filtreler.
    op.create_index(
        "ix_inspection_stats_lookup",
        "inspection_stats",
        ["brand", "model", "vehicle_age_years"],
    )


def downgrade() -> None:
    op.drop_index("ix_inspection_stats_lookup", table_name="inspection_stats")
    op.drop_index("ix_inspection_stats_data_year", table_name="inspection_stats")
    op.drop_index("ix_inspection_stats_vehicle_age_years", table_name="inspection_stats")
    op.drop_index("ix_inspection_stats_category", table_name="inspection_stats")
    op.drop_index("ix_inspection_stats_engine_code", table_name="inspection_stats")
    op.drop_index("ix_inspection_stats_model", table_name="inspection_stats")
    op.drop_index("ix_inspection_stats_brand", table_name="inspection_stats")
    op.drop_table("inspection_stats")
    op.execute("DROP TYPE IF EXISTS inspection_source_type")
