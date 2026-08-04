""""ben de yasadim" onay tablosu

Revision ID: 0004
Revises: 0003
Create Date: 2026-08-04

issue_confirmations: kullanicilarin mevcut kronik ariza kayitlarina verdigi
"ben de yasadim / yasamadim" oylari.

Kullanici basina tek oy, veritabani seviyesinde unique constraint ile
garanti altina alinir -- uygulama katmanindaki kontrol yeterli degildir,
es zamanli iki istek ayni kullanicidan iki oy yazabilirdi.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004"
down_revision: Union[str, None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    confirmation_vote = postgresql.ENUM(
        "experienced",
        "not_experienced",
        name="confirmation_vote",
        create_type=False,
    )
    confirmation_vote.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "issue_confirmations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "chronic_issue_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("chronic_issues.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("vote", confirmation_vote, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("chronic_issue_id", "user_id", name="uq_issue_confirmation_user"),
    )
    op.create_index(
        "ix_issue_confirmations_chronic_issue_id", "issue_confirmations", ["chronic_issue_id"]
    )
    op.create_index("ix_issue_confirmations_user_id", "issue_confirmations", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_issue_confirmations_user_id", table_name="issue_confirmations")
    op.drop_index("ix_issue_confirmations_chronic_issue_id", table_name="issue_confirmations")
    op.drop_table("issue_confirmations")
    op.execute("DROP TYPE IF EXISTS confirmation_vote")
