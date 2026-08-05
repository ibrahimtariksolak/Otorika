"""resmi kaynak tipi

Revision ID: 0007
Revises: 0006
Create Date: 2026-08-05

chronic_issue_source_type ENUM'una 'official' degeri eklenir.

Neden ayri tip: yargi karari, editoryal arastirmadan nitelik olarak
farklidir. Editoryal kayit bir derleyicinin kanaatidir; yargi karari
bilirkisi teknik tespitine dayanir, dosya numarasiyla dogrulanabilir ve
FSEK m.31 uyarinca telif korumasi disindadir. Ikisini ayni kovaya koymak,
arayuzde 'bu bilgi ne kadar guvenilir' sorusunu cevaplanamaz yapardi.
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0007"
down_revision: Union[str, None] = "0006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # PostgreSQL 12 oncesinde ALTER TYPE ... ADD VALUE transaction icinde
    # calismaz; Alembic migration'i transaction icinde calistirdigi icin
    # COMMIT ile kapatiyoruz (12+ icin zararsiz).
    op.execute("COMMIT")
    op.execute(
        "ALTER TYPE chronic_issue_source_type ADD VALUE IF NOT EXISTS 'official'"
    )


def downgrade() -> None:
    # PostgreSQL bir ENUM'dan tek degeri kaldirmayi desteklemez; tipin
    # tamamini yeniden olusturmak gerekir. Degerin kalmasi zararsiz.
    pass
