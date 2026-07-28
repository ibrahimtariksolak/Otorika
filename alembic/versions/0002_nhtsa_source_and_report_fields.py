"""nhtsa kaynak tipi + kullanici ariza bildirimi alanlari

Revision ID: 0002
Revises: 0001
Create Date: 2026-07-26

Iki degisiklik:

1. chronic_issue_source_type ENUM'una 'nhtsa' degeri eklenir. NHTSA (ABD
   Karayolu Trafik Guvenligi Idaresi) verisinden turetilen kayitlarin
   editoryel ve topluluk kayitlarindan ayirt edilebilmesi icin.

2. chronic_issue_reports tablosuna kullanici bildirim akisi icin gereken
   alanlar eklenir: title (kisa baslik), year (arac model yili),
   mileage_km (kilometre) ve moderator_note (red/onay gerekcesi).

Not: PostgreSQL'de ALTER TYPE ... ADD VALUE, PostgreSQL 12 oncesinde
transaction icinde calismaz. Alembic varsayilan olarak migration'i bir
transaction icinde calistirdigi icin COMMIT ile transaction'i kapatiyoruz.
PostgreSQL 12+ bunu zaten destekler; COMMIT zararsizdir.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("COMMIT")
    op.execute("ALTER TYPE chronic_issue_source_type ADD VALUE IF NOT EXISTS 'nhtsa'")

    op.add_column("chronic_issue_reports", sa.Column("title", sa.String(255), nullable=True))
    op.add_column("chronic_issue_reports", sa.Column("year", sa.Integer, nullable=True))
    op.add_column("chronic_issue_reports", sa.Column("mileage_km", sa.Integer, nullable=True))
    op.add_column("chronic_issue_reports", sa.Column("moderator_note", sa.Text, nullable=True))

    op.create_index(
        "ix_chronic_issue_reports_reporter_id", "chronic_issue_reports", ["reporter_id"]
    )
    op.create_index(
        "ix_chronic_issue_reports_is_moderated", "chronic_issue_reports", ["is_moderated"]
    )


def downgrade() -> None:
    op.drop_index("ix_chronic_issue_reports_is_moderated", table_name="chronic_issue_reports")
    op.drop_index("ix_chronic_issue_reports_reporter_id", table_name="chronic_issue_reports")

    op.drop_column("chronic_issue_reports", "moderator_note")
    op.drop_column("chronic_issue_reports", "mileage_km")
    op.drop_column("chronic_issue_reports", "year")
    op.drop_column("chronic_issue_reports", "title")

    # PostgreSQL bir ENUM'dan tek bir degeri kaldirmayi desteklemez; geri alma
    # icin tipin tamamini yeniden olusturmak gerekir. 'nhtsa' degerinin ENUM'da
    # kalmasi zararsiz oldugu icin burada bilincli olarak bir sey yapmiyoruz.
