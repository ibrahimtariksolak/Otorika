"""
Veritabanında halihazırda duran, maskelenmemiş kullanıcı serbest metnini
geriye dönük maskeler.

NEDEN GEREKLİ

`app/api/v1/issue_reports.py` ve `app/services/diagnosis_service.py`
artık yeni gelen `ChronicIssueReport.description` ve
`DiagnosisRequest.user_description` metnini `seed/redact.py` ile
maskeliyor (bkz. ilgili commit). Ama bu düzeltme yalnızca BUNDAN SONRA
yazılan kayıtları kapsar -- düzeltmeden önce kaydedilmiş satırlar hâlâ
ham (maskelenmemiş) metin taşıyor.

NEDEN ALEMBIC MIGRATION DEĞİL

Bu, geri dönüşü olmayan bir metin mutasyonu (orijinal metin kaybolur).
Migration'lar deploy sırasında kimse izlemeden otomatik çalışır; bu
işlemin çalıştırılıp çalıştırılmayacağı ve sonucu, çalıştırmadan önce bir
insan tarafından görülmeli. `scripts/make_admin.py` ile aynı gerekçe:
hassas, kasıtlı olarak elle çalıştırılan bir işlem.

KULLANIM

    python -m scripts.redact_existing_pii              # kuru çalışma (varsayılan)
    python -m scripts.redact_existing_pii --apply       # gerçekten yaz ve commit et
"""
from __future__ import annotations

import argparse

from app.db.session import SessionLocal
from app.models.chronic_issue import ChronicIssueReport
from app.models.diagnosis import DiagnosisRequest
from seed.redact import redact_free_text, redaction_report


def _process(label: str, rows, field: str, apply: bool) -> None:
    touched = 0
    total_matches: dict[str, int] = {}

    for row in rows:
        original = getattr(row, field) or ""
        report = redaction_report(original)
        matches = sum(report.values())
        if matches == 0:
            continue

        touched += 1
        for name, count in report.items():
            if count:
                total_matches[name] = total_matches.get(name, 0) + count

        if apply:
            setattr(row, field, redact_free_text(original))

    print(f"{label}: {touched} kayıtta kişisel veri deseni bulundu.")
    if total_matches:
        for name, count in sorted(total_matches.items(), key=lambda kv: -kv[1]):
            print(f"  - {name}: {count} eşleşme")
    if not apply and touched:
        print(f"  (kuru çalışma -- yazmak için --apply verin)")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Var olan kayıtlardaki kullanıcı serbest metnini geriye dönük maskeler."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Varsayılan kuru çalışmanın aksine gerçekten yaz ve commit et.",
    )
    args = parser.parse_args()

    db = SessionLocal()
    try:
        _process(
            "chronic_issue_reports.description",
            db.query(ChronicIssueReport).all(),
            "description",
            args.apply,
        )
        _process(
            "diagnosis_requests.user_description",
            db.query(DiagnosisRequest).all(),
            "user_description",
            args.apply,
        )
        if args.apply:
            db.commit()
            print("Değişiklikler yazıldı.")
        else:
            print("\nHiçbir şey değiştirilmedi (kuru çalışma). Yazmak için --apply ekleyin.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
