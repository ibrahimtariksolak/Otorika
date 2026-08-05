"""
mot_ingest.py ciktisini inspection_stats tablosuna yukler.

Yukleme YENILEYICI (idempotent): ayni (marka, model, yas, kategori,
kaynak, veri yili) icin tek kayit tutulur. Script iki kez calistirilirsa
veri ikiye katlanmaz -- veri hatlari en cok tekrar calistirmadan bozulur.

Kullanim:
    python -m seed.load_mot --file seed/mot_stats.json
    python -m seed.load_mot --file seed/mot_stats.json --replace-year 2024
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from sqlalchemy import delete, select

from app.db.session import SessionLocal
from app.models.inspection_stat import InspectionSourceType, InspectionStat

DEFAULT_FILE = Path(__file__).parent / "mot_stats.json"


def load(path: Path, replace_year: int | None) -> tuple[int, int]:
    records = json.loads(path.read_text(encoding="utf-8"))
    created = updated = 0

    with SessionLocal() as session:
        if replace_year is not None:
            # Bir yilin verisini bastan yuklemek isteniyorsa once temizle.
            # Kaynak dosya guncellendiginde (DVSA veriyi revize ediyor)
            # eski kayitlarin oylece kalmasi sessiz tutarsizlik yaratir.
            session.execute(
                delete(InspectionStat).where(
                    InspectionStat.source_type == InspectionSourceType.UK_MOT,
                    InspectionStat.data_year == replace_year,
                )
            )

        for row in records:
            existing = session.execute(
                select(InspectionStat).where(
                    InspectionStat.brand == row["brand"],
                    InspectionStat.model == row["model"],
                    InspectionStat.category == row["category"],
                    InspectionStat.vehicle_age_years == row["vehicle_age_years"],
                    InspectionStat.data_year == row["data_year"],
                    InspectionStat.source_type == InspectionSourceType.UK_MOT,
                )
            ).scalar_one_or_none()

            values = {
                "engine_code": row.get("engine_code"),
                "year_from": row.get("year_from"),
                "year_to": row.get("year_to"),
                "component_label": row.get("component_label") or "",
                "test_count": row["test_count"],
                "failure_count": row["failure_count"],
                "failure_rate": row["failure_rate"],
                "baseline_rate": row["baseline_rate"],
                "source_note": row["source_note"],
            }

            if existing is not None:
                for key, value in values.items():
                    setattr(existing, key, value)
                updated += 1
            else:
                session.add(
                    InspectionStat(
                        brand=row["brand"],
                        model=row["model"],
                        category=row["category"],
                        vehicle_age_years=row["vehicle_age_years"],
                        data_year=row["data_year"],
                        source_type=InspectionSourceType.UK_MOT,
                        **values,
                    )
                )
                created += 1

        session.commit()

    return created, updated


def main() -> None:
    parser = argparse.ArgumentParser(description="MOT istatistiklerini veritabanına yükler.")
    parser.add_argument("--file", default=str(DEFAULT_FILE))
    parser.add_argument(
        "--replace-year",
        type=int,
        default=None,
        help="bu veri yılına ait mevcut MOT kayıtlarını önce sil",
    )
    args = parser.parse_args()

    path = Path(args.file)
    if not path.exists():
        parser.error(f"dosya bulunamadı: {path}\nÖnce: python -m seed.mot_ingest ...")

    created, updated = load(path, args.replace_year)
    print(f"{created} yeni kayıt, {updated} güncelleme.")


if __name__ == "__main__":
    main()
