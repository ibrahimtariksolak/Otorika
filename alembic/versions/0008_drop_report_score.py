"""sorgu gecmisinden skor ve hukum kaldir

Revision ID: 0008
Revises: 0007
Create Date: 2026-08-05

report_queries tablosundan `overall_score` ve `verdict` kaldirilir;
yerine `safety_critical_count` eklenir.

NEDEN

Rapor artik puan vermiyor. Sikayet sayisi bir kesirin yalnizca PAYI:
kac aracin yolda oldugunu (payda) bilmedigimiz icin "34 kayit"in ne
kadar kotu oldugunu soyleyemeyiz. Sonuc, guvenilirligi degil SATIS
HACMINI olcuyordu -- dunyanin en cok satan otomobili en cok sikayeti de
topladigi icin Toyota Corolla "DIKKATLI OLUN" cikiyordu.

Ayni ilke muayene verisinde (inspection_stats) zaten uygulanmisti:
orada payda ve baseline var, o yuzden orada oran yayinlamak mesru.
Burada yoktu ve puanlama yine de yapiliyordu.

Gecmis kayitlarda saklanan eski skorlar da anlamsiz oldugu icin
kolonlar dusuruluyor; verinin kalmasi ileride yanlislikla
kullanilmasina davetiye olurdu.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: Union[str, None] = "0007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "report_queries",
        sa.Column(
            "safety_critical_count",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
    )
    op.drop_column("report_queries", "overall_score")
    op.drop_column("report_queries", "verdict")


def downgrade() -> None:
    # Eski skorlar geri getirilemez (hesaplama kaldirildi); geri alimda
    # notr varsayilanlarla kolonlari yeniden olusturuyoruz.
    op.add_column(
        "report_queries",
        sa.Column("overall_score", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "report_queries",
        sa.Column(
            "verdict", sa.String(32), nullable=False, server_default="veri_yok"
        ),
    )
    op.drop_column("report_queries", "safety_critical_count")
