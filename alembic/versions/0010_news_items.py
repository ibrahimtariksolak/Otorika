"""arac haberleri: editoryal, onayli, kaynakli

Revision ID: 0010
Revises: 0009
Create Date: 2026-10-28

NEDEN

CLAUDE.md acik is 5. Geri cagirma once NHTSA recall API'si uzerinden
bagimsiz bir ozellik olarak denendi ve kaldirildi: yalnizca ABD'de satilan
araclari kapsiyordu. Turkiye'de toplu cekilebilecek resmi bir kaynak yok
(GUBIS'te arac kaydi yok; Sanayi Bakanligi servisi sase numarasiyla
kisisel sorgu). Bu yuzden haberler -- recall dahil -- editoryal girilir ve
yayin oncesi onaylanir.

1. source_name ve source_date NULLABLE DEGIL. Fiyat/kampanya rakamlari
   eskir; tarihsiz rakam, olcum tarihi bilinmeyen olcum kadar yaniltici.
   inspection_stats.source_note ile ayni ilke: atif kayittan ayrilamaz.
2. Taslak/yayin durumu ve published_by/published_at: moderasyondaki
   denetim izinin aynisi (bkz. 0005). "Bu neden yayinda" sorusunun
   cevabi olmadan editoryal surec hesap verebilir degil.
3. Yorum/begeni tablosu YOK -- bilincli (forum reddedildi).
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0010"
down_revision: Union[str, None] = "0009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    news_kind = postgresql.ENUM("recall", "launch", "price", name="news_kind", create_type=False)
    news_status = postgresql.ENUM("draft", "published", name="news_status", create_type=False)
    news_kind.create(op.get_bind(), checkfirst=True)
    news_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "news_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("kind", news_kind, nullable=False),
        sa.Column("status", news_status, nullable=False, server_default="draft"),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("body", sa.Text(), nullable=True),
        sa.Column("brand", sa.String(100), nullable=True),
        sa.Column("model", sa.String(100), nullable=True),
        sa.Column("source_name", sa.String(200), nullable=False),
        sa.Column("source_url", sa.String(500), nullable=True),
        sa.Column("source_date", sa.Date(), nullable=False),
        sa.Column(
            "created_by_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column(
            "published_by_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=True,
        ),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
    )
    op.create_index("ix_news_items_brand", "news_items", ["brand"])
    op.create_index("ix_news_items_model", "news_items", ["model"])
    op.create_index("ix_news_items_public", "news_items", ["status", "published_at"])


def downgrade() -> None:
    op.drop_index("ix_news_items_public", table_name="news_items")
    op.drop_index("ix_news_items_model", table_name="news_items")
    op.drop_index("ix_news_items_brand", table_name="news_items")
    op.drop_table("news_items")
    op.execute("DROP TYPE IF EXISTS news_status")
    op.execute("DROP TYPE IF EXISTS news_kind")
