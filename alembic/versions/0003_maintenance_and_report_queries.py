"""bakim kayitlari ve sorgulama gecmisi tablolari

Revision ID: 0003
Revises: 0002
Create Date: 2026-08-03

Iki yeni tablo:

- maintenance_records : aracin bakim/gider gunlugu (Modul C'yi besler)
- report_queries      : satin alma oncesi rapor sorgulama gecmisi

Not: report_queries raporun KENDISINI saklamaz, yalnizca girdi + ozet sonuc.
Rapor deterministik uretildigi icin ayni girdiyle her zaman yeniden
hesaplanabilir; boylece veritabani buyudukce eski sorgu da guncel veriyle
yeniden degerlendirilir.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    maintenance_type = postgresql.ENUM(
        "periodic",
        "engine",
        "transmission",
        "brakes",
        "suspension",
        "electrical",
        "tires",
        "inspection",
        "insurance",
        "other",
        name="maintenance_type",
        create_type=False,
    )
    maintenance_type.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "maintenance_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "vehicle_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("vehicles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("type", maintenance_type, nullable=False, server_default="periodic"),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("performed_on", sa.Date, nullable=False),
        sa.Column("mileage_km", sa.Integer, nullable=True),
        sa.Column("cost_try", sa.Numeric(10, 2), nullable=True),
        sa.Column("service_name", sa.String(255), nullable=True),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index(
        "ix_maintenance_records_vehicle_id", "maintenance_records", ["vehicle_id"]
    )
    op.create_index(
        "ix_maintenance_records_performed_on", "maintenance_records", ["performed_on"]
    )

    op.create_table(
        "report_queries",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("brand", sa.String(100), nullable=False),
        sa.Column("model", sa.String(100), nullable=False),
        sa.Column("engine_code", sa.String(50), nullable=True),
        sa.Column("year", sa.Integer, nullable=True),
        sa.Column("mileage_km", sa.Integer, nullable=True),
        sa.Column("overall_score", sa.Integer, nullable=False),
        sa.Column("verdict", sa.String(32), nullable=False),
        sa.Column("issue_count", sa.Integer, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_report_queries_user_id", "report_queries", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_report_queries_user_id", table_name="report_queries")
    op.drop_table("report_queries")

    op.drop_index("ix_maintenance_records_performed_on", table_name="maintenance_records")
    op.drop_index("ix_maintenance_records_vehicle_id", table_name="maintenance_records")
    op.drop_table("maintenance_records")

    op.execute("DROP TYPE IF EXISTS maintenance_type")
