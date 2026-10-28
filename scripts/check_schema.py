"""
Alembic damgasi ile GERCEK sema durumunu karsilastirir.

NEDEN GEREKLI

Gercek bir kurulumda `alembic upgrade head` hicbir sey yapmadan dondu ama
`inspection_stats` tablosu yoktu. Yani `alembic_version` tablosu "0008'deyim"
diyordu, sema ise 0005 seviyesindeydi. Bu sessiz bir tutarsizlik: alembic
yalnizca kendi damgasina bakar, tablolarin gercekten var olup olmadigini
kontrol etmez.

Boyle bir durumda korlemesine `stamp` ya da `downgrade` calistirmak veri
kaybettirebilir. Bu betik once GERCEGI olcer, sonra ne yapilmasi
gerektigini soyler -- kendisi hicbir sey DEGISTIRMEZ.

Kullanim:
    python -m scripts.check_schema
"""
from __future__ import annotations

import sys
import warnings

from sqlalchemy import inspect, text
from sqlalchemy.exc import SAWarning

from app.db.session import engine

#: Her migration'in getirdigi, VARLIGI KOLAY OLCULEN degisiklik.
#
# Sema seviyesini tablolarin/kolonlarin gercek varligindan cikariyoruz;
# alembic_version'a guvenmiyoruz -- zaten sorun tam olarak o.
CHECKS: list[tuple[str, str, str]] = [
    ("0001", "table", "users"),
    ("0002", "column", "chronic_issues.engine_code"),
    ("0003", "table", "maintenance_records"),
    ("0004", "table", "issue_confirmations"),
    ("0005", "table", "chronic_issue_reports"),
    ("0006", "table", "inspection_stats"),
    ("0008", "column", "report_queries.safety_critical_count"),
]


def _exists(inspector, kind: str, name: str) -> bool:
    if kind == "table":
        return inspector.has_table(name)
    table, column = name.split(".")
    if not inspector.has_table(table):
        return False
    # pgvector'in `vector` tipi SQLAlchemy'nin yerlesik tip sozlugunde yok;
    # kolonlari listelerken zararsiz ama gurultulu bir uyari basiyor.
    # Burada yalnizca kolon ADLARINA bakiyoruz, tipleri onemsiz.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SAWarning)
        return column in {c["name"] for c in inspector.get_columns(table)}


def main() -> None:
    inspector = inspect(engine)

    with engine.connect() as conn:
        try:
            stamped = conn.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar()
        except Exception:
            stamped = None

    print(f"alembic damgasi : {stamped or '(alembic_version tablosu yok)'}")
    print("\nGERÇEK ŞEMA:")

    # 0007 enum degeri ekliyor; tablo/kolon degil, ayri sorgu gerektiriyor.
    with engine.connect() as conn:
        try:
            values = conn.execute(
                text(
                    "SELECT e.enumlabel FROM pg_enum e "
                    "JOIN pg_type t ON t.oid = e.enumtypid "
                    "WHERE t.typname = 'chronic_issue_source_type'"
                )
            ).scalars().all()
        except Exception:
            values = []

    results = [
        (rev, name, _exists(inspector, kind, name)) for rev, kind, name in CHECKS
    ]
    results.append(("0007", "source_type enum 'official'", "official" in values))
    results.sort(key=lambda r: r[0])

    missing = [rev for rev, _, ok in results if not ok]
    for revision, name, ok in results:
        print(f"  {revision}  {name:42} {'var' if ok else 'YOK'}")

    print()
    if not missing:
        print("Şema eksiksiz. Damga ile uyumsuzluk yoksa yapılacak bir şey yok.")
        return

    first_missing = min(set(missing))
    # Damga, eksik olan ilk migration'in BIR ONCESINE cekilir; boylece
    # `upgrade` o migration'dan itibaren yeniden calisir. Eksik olan ilk
    # migration'in KENDISINE damgalamak, onu "uygulandi" saymak olurdu --
    # yani sorunu aynen korumak.
    predecessor = f"{int(first_missing) - 1:04d}"

    print(f"EKSİK: {', '.join(sorted(set(missing)))}")
    print(
        "\nDamga şemadan İLERİDE. `alembic upgrade head` bu durumda hiçbir şey\n"
        "yapmaz -- zaten head'de olduğunu sanıyor.\n"
        "\nÇözüm: damgayı eksik olan ilk migration'ın BİR ÖNCESİNE çekip\n"
        "yeniden yükseltin. Aradaki migration'lar tekrar çalışacak; 0007 ve\n"
        "0008 bunu kaldırabilecek şekilde yazıldı (var olanı yeniden\n"
        "eklemeye çalışmazlar), dolayısıyla MEVCUT VERİ KAYBOLMAZ.\n"
        "\nÖnce yedek alın:\n"
        "    docker compose exec db pg_dump -U otorika otorika > yedek.sql\n"
        "\nSonra:\n"
        f"    alembic stamp {predecessor}\n"
        "    alembic upgrade head\n"
        "    python -m scripts.check_schema      # doğrulayın"
    )
    sys.exit(1)


if __name__ == "__main__":
    main()
