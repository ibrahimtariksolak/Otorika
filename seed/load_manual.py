"""
Elle arastirilan kayitlari dogrular ve veritabanina yukler.

Dogrulamayi GECEMEYEN kayit yuklenmez ve script sifir disi kodla biter --
yani bir CI adimina baglanabilir. Kurali tavsiye olarak birakmak, er ya da
gec unutmak demektir.

Kullanim:
    python -m seed.load_manual --dry-run    # yalnizca dogrula, yazma
    python -m seed.load_manual
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sqlalchemy import select

from app.db.session import SessionLocal
from app.services.embedding_service import get_embedding_provider
from app.models.chronic_issue import (
    ChronicIssue,
    ChronicIssueConfidence,
    ChronicIssueSourceType,
)
from seed.manual_records import (
    MANUAL_DIR,
    ManualRecord,
    SourceKind,
    load_records,
    source_note_for,
)


def _source_type_for(record: ManualRecord) -> ChronicIssueSourceType:
    """
    Kaydin kaynak tipi, EN AGIR kanitina gore belirlenir.

    Yargi karari varsa kayit 'official'dir; forum gonderileriyle
    desteklenmis olmasi bunu zayiflatmaz. Tersi de gecerli: yalnizca
    forum varsa 'community'dir, ne kadar cok olursa olsun.
    """
    kinds = {s.kind for s in record.sources}
    if SourceKind.OFFICIAL in kinds:
        return ChronicIssueSourceType.OFFICIAL
    if SourceKind.MANUFACTURER in kinds or SourceKind.TECHNICAL in kinds:
        return ChronicIssueSourceType.EDITORIAL
    return ChronicIssueSourceType.COMMUNITY


def load(directory: Path, dry_run: bool) -> int:
    """Donus: kabuk cikis kodu (0 = her sey yolunda)."""
    results = load_records(directory)
    if not results:
        print(f"{directory} içinde kayıt bulunamadı.", file=sys.stderr)
        return 0

    valid = [(r, v) for r, v in results if v.ok]
    invalid = [(r, v) for r, v in results if not v.ok]

    for _record, result in results:
        for warning in result.warnings:
            print(f"  UYARI  {warning}", file=sys.stderr)
    for _record, result in invalid:
        for error in result.errors:
            print(f"  HATA   {error}", file=sys.stderr)

    print(
        f"\n{len(results)} kayıt okundu: {len(valid)} geçerli, "
        f"{len(invalid)} reddedildi.",
        file=sys.stderr,
    )

    if dry_run:
        print("--dry-run: hiçbir şey yazılmadı.", file=sys.stderr)
        return 1 if invalid else 0

    created = updated = 0
    provider = get_embedding_provider()
    with SessionLocal() as session:
        for record, _result in valid:
            existing = session.execute(
                select(ChronicIssue).where(
                    ChronicIssue.brand == record.brand,
                    ChronicIssue.model == record.model,
                    ChronicIssue.title == record.title,
                )
            ).scalar_one_or_none()

            values = {
                "engine_code": record.engine_code,
                "year_from": record.year_from,
                "year_to": record.year_to,
                "symptom": record.symptom,
                "probable_cause": record.probable_cause,
                "estimated_cost_min_try": record.estimated_cost_min_try,
                "estimated_cost_max_try": record.estimated_cost_max_try,
                "source_type": _source_type_for(record),
                "source_note": source_note_for(record),
                "confidence": ChronicIssueConfidence(record.confidence),
            }

            # Embedding ZORUNLU. Olmadan kayit RAG aramasinda hic gorunmez
            # ve (duzeltilmeden once) tum benzerlik aramasini cokertiyordu.
            # Metin degistiginde yeniden uretilmeli, yoksa arama eski metne
            # gore eslesmeye devam eder.
            embedding = provider.embed(f"{record.symptom} {record.probable_cause}")

            if existing is not None:
                for key, value in values.items():
                    setattr(existing, key, value)
                existing.embedding = embedding
                updated += 1
            else:
                session.add(
                    ChronicIssue(
                        brand=record.brand,
                        model=record.model,
                        title=record.title,
                        # Elle girilen kayit dogrulama sayaciyla baslamaz;
                        # "ben de yasadim" onaylari zamanla artirir.
                        verification_count=0,
                        embedding=embedding,
                        **values,
                    )
                )
                created += 1
        session.commit()

    print(f"{created} yeni kayıt, {updated} güncelleme.", file=sys.stderr)
    return 1 if invalid else 0


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Elle araştırılan kronik arıza kayıtlarını doğrular ve yükler."
    )
    parser.add_argument("--dir", default=str(MANUAL_DIR))
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="yalnızca doğrula, veritabanına yazma",
    )
    args = parser.parse_args()

    raise SystemExit(load(Path(args.dir), args.dry_run))


if __name__ == "__main__":
    main()
