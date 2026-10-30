"""
Editoryal icerik icin oncelikli is listesi: hangi modelde veri eksik?

NEDEN BU BETIK VAR

CLAUDE.md acik is 2: kronik ariza kayitlarinin ~%97'si NHTSA'dan, yani ABD
pazarindan. Kalici cozum elle arastirilmis editoryal kayit -- ama "hangi
araclarla baslamali" sorusu tahminle cevaplanirsa emek yanlis yere gider
(300 kayitlik bir veritabaninda Bentley'e yazilan her satir Clio'ya
yazilmamis demektir, bkz. seed/tr_market.py Segment).

Bu betik o soruyu OLCER: secim agacindaki her model icin

  * Turkiye'ye ozgu kayit (editoryal + topluluk + resmi) sayisi
  * NHTSA kaydi sayisi (ABD pazari -- TR kapsami SAYILMAZ: ayni model adi
    farkli motor/donanimla satiliyor olabilir)
  * istatistiksel olarak kullanilabilir muayene verisi var mi

ve markanin hacim segmentine gore oncelik sirasina koyar.

KAYIT URETMEZ. Hangi kaydin yazilacagini bir insan arastirir; format ve
kurallar seed/manual_records.py'de (her kayit en az iki bagimsiz kaynak).

KULLANIM
    python -m scripts.coverage_gaps                 # ilk 40 bosluk
    python -m scripts.coverage_gaps --limit 0       # tamami
    python -m scripts.coverage_gaps --csv bosluklar.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import dataclass
from pathlib import Path

from seed.tr_market import BRANDS_BY_NAME, Segment

TREE_FILE = Path(__file__).resolve().parents[1] / "seed" / "car_tree_v2.json"

#: Veri toplama sirasi -- tr_market.Segment'in kendi gerekcesiyle.
SEGMENT_ORDER = {
    Segment.VOLUME: 0,
    Segment.MAINSTREAM: 1,
    Segment.PREMIUM: 2,
    Segment.NEW_ENTRANT: 3,
    Segment.NICHE: 4,
}


@dataclass(frozen=True)
class ModelCoverage:
    brand: str
    model: str
    tr_records: int       # editoryal + topluluk + resmi
    nhtsa_records: int
    has_inspection: bool
    # Ingiltere yollarindaki yayginlik: bu modelin en kalabalik muayene
    # grubundaki test sayisi. Turkiye satis verimiz yok; Avrupa pazarinda
    # ne kadar yaygin oldugunun OLCULMUS tek gostergesi bu.
    inspection_tests: int = 0

    @property
    def segment(self) -> Segment:
        coverage = BRANDS_BY_NAME.get(self.brand)
        return coverage.segment if coverage else Segment.NICHE

    @property
    def gap(self) -> str:
        """
        Boslugun turu. Siralama da bu sirayla yapilir.

        "hic veri yok" en kotusu: kullanici bu araci sordugunda yalnizca
        NoDataNotice gorur. "yalnizca ABD verisi" ikinci: kayit var ama
        Turkiye'deki motor/donanimla ortusmeyebilir.
        """
        if self.tr_records > 0:
            return "TR kaydi var"
        if self.nhtsa_records == 0:
            return "yalnizca muayene" if self.has_inspection else "hic veri yok"
        # Yalnizca ABD kaydi var ve Ingiltere muayenesinde gorulmuyor. Bu
        # bir ONCELIK sinyali, kesin hukum DEGIL: Highlander gibi gercekten
        # ABD'ye ozgu olanlarin yani sira yeni modeller (3 yasindan kucuk
        # arac muayeneye girmez) ve Sonata, Accent gibi Turkiye'de satilmis
        # araclar da buraya duser. Bu yuzden kod bu etiketle hicbir seyi
        # SILMEZ; yalnizca is listesinin sonuna birakir. Muayene eslemesi
        # olmayan marka (Chevrolet) icin sinyal hic yok.
        coverage = BRANDS_BY_NAME.get(self.brand)
        if not self.has_inspection and coverage is not None and coverage.mot:
            return US_ONLY
        return "yalnizca ABD verisi"


US_ONLY = "muayenede gorulmuyor"

_GAP_ORDER = {
    "hic veri yok": 0,
    "yalnizca muayene": 1,
    "yalnizca ABD verisi": 2,
    US_ONLY: 3,
    "TR kaydi var": 4,
}

#: Is listesine girmeyen bosluk turleri.
_NOT_WORK = {"TR kaydi var", US_ONLY}


def rank_gaps(rows: list[ModelCoverage]) -> list[ModelCoverage]:
    """
    Once marka hacmi, sonra boslugun agirligi.

    Hacim once gelir: hacimli bir markanin "yalnizca ABD verisi" olan modeli,
    nis bir markanin hic verisi olmayan modelinden daha cok kullaniciya
    dokunur. Ayni bosluk icinde yollarda daha yaygin olan once gelir.

    TR kaydi olan ve muhtemelen ABD'ye ozgu modeller listeye girmez -- is
    listesi, emek harcanmaya deger bosluklarin listesidir.
    """
    gaps = [r for r in rows if r.gap not in _NOT_WORK]
    return sorted(
        gaps,
        key=lambda r: (
            SEGMENT_ORDER[r.segment],
            _GAP_ORDER[r.gap],
            -r.inspection_tests,
            r.brand,
            r.model,
        ),
    )


def measure(db) -> list[ModelCoverage]:
    """Secim agacindaki her model icin kapsami veritabanindan olcer."""
    from sqlalchemy import case, func, select

    from app.models.chronic_issue import ChronicIssue, ChronicIssueSourceType
    from app.models.inspection_stat import InspectionStat
    from app.services.inspection_stat_service import MIN_TEST_COUNT

    tree = json.loads(TREE_FILE.read_text(encoding="utf-8"))

    is_nhtsa = ChronicIssue.source_type == ChronicIssueSourceType.NHTSA
    issue_rows = db.execute(
        select(
            func.lower(ChronicIssue.brand),
            func.lower(ChronicIssue.model),
            func.sum(case((is_nhtsa, 0), else_=1)),
            func.sum(case((is_nhtsa, 1), else_=0)),
        ).group_by(func.lower(ChronicIssue.brand), func.lower(ChronicIssue.model))
    ).all()
    issues = {(b, m): (int(tr or 0), int(us or 0)) for b, m, tr, us in issue_rows}

    inspected: dict[tuple[str, str], tuple[str, str, int]] = {}
    for brand, model, tests in db.execute(
        select(InspectionStat.brand, InspectionStat.model, func.max(InspectionStat.test_count))
        .where(InspectionStat.test_count >= MIN_TEST_COUNT)
        .group_by(InspectionStat.brand, InspectionStat.model)
    ).all():
        inspected[(brand.lower(), model.lower())] = (brand, model, int(tests))

    # Evren = secim agaci BIRLESIM muayene verisi. Agac kayit kaynaklarindan
    # turetildigi icin HIC kaydi olmayan model agacta yoktur -- yalnizca
    # agaca bakmak, en buyuk boslugu (yollarda yaygin, bizde sifir kayit)
    # tam olarak gorunmez kilardi.
    universe: dict[tuple[str, str], tuple[str, str]] = {}
    for brand, models in tree.items():
        for model in models:
            universe[(brand.lower(), model.lower())] = (brand, model)
    for key, (brand, model, _) in inspected.items():
        universe.setdefault(key, (brand, model))

    result = []
    for key, (brand, model) in universe.items():
        tr, us = issues.get(key, (0, 0))
        tests = inspected[key][2] if key in inspected else 0
        result.append(ModelCoverage(brand, model, tr, us, key in inspected, tests))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Editoryal icerik icin kapsam boslugu listesi.")
    parser.add_argument("--limit", type=int, default=40, help="0 = tamami")
    parser.add_argument("--csv", type=Path, default=None, help="CSV olarak da yaz")
    args = parser.parse_args()

    from app.db.session import SessionLocal

    with SessionLocal() as db:
        rows = measure(db)

    if not rows:
        # Sessiz basari yok: bos agac ya da bos olcum, "bosluk yok" demek DEGIL.
        raise SystemExit(f"Secim agaci bos ya da okunamadi: {TREE_FILE}")

    ranked = rank_gaps(rows)
    shown = ranked if args.limit == 0 else ranked[: args.limit]

    total = len(rows)
    by_gap: dict[str, int] = {}
    for r in rows:
        by_gap[r.gap] = by_gap.get(r.gap, 0) + 1
    print(f"{total} model olculdu (secim agaci + muayene verisi).")
    for gap in _GAP_ORDER:
        print(f"  {gap:24s} {by_gap.get(gap, 0):4d}  (%{100 * by_gap.get(gap, 0) / total:.0f})")
    print()
    print(f"{'segment':12s} {'bosluk':24s} {'TR':>4s} {'ABD':>5s} {'muayene':>8s}  arac")
    for r in shown:
        print(
            f"{r.segment.value:12s} {r.gap:24s} {r.tr_records:4d} {r.nhtsa_records:5d} "
            f"{r.inspection_tests:8d}  {r.brand} {r.model}"
        )

    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(
                ["segment", "bosluk", "tr_kayit", "abd_kayit", "muayene_test", "marka", "model"]
            )
            for r in ranked:
                writer.writerow([r.segment.value, r.gap, r.tr_records, r.nhtsa_records,
                                 r.inspection_tests, r.brand, r.model])
        print(f"\n{len(ranked)} bosluk -> {args.csv}", file=sys.stderr)


if __name__ == "__main__":
    main()
