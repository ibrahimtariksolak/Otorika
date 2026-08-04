"""moderasyon denetim izi

Revision ID: 0005
Revises: 0004
Create Date: 2026-08-04

chronic_issue_reports tablosuna moderated_by_id ve moderated_at eklenir.

Neden: moderasyon kararlari geri donuk olarak sorgulanabilir olmali.
"Bu kayit neden onaylandi, kim onayladi" sorusunun cevabi olmadan
moderasyon hesap verebilir degildir. is_moderated/is_approved tek basina
kararin VERILDIGINI soyluyor ama KIM tarafindan ve NE ZAMAN oldugunu
soylemiyordu.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005"
down_revision: Union[str, None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "chronic_issue_reports",
        sa.Column(
            "moderated_by_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=True,
        ),
    )
    op.add_column(
        "chronic_issue_reports",
        sa.Column("moderated_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("chronic_issue_reports", "moderated_at")
    op.drop_column("chronic_issue_reports", "moderated_by_id")
