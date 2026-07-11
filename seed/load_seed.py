"""
Kronik arıza seed verisini (chronic_issues_seed.json) veritabanına yükler ve
her kayıt için embedding üretip pgvector kolonuna yazar.

Kullanım:
    python -m seed.load_seed

Not: Bu script'i çalıştırmadan önce migration'ların uygulanmış olması gerekir:
    alembic upgrade head
"""
import json
from pathlib import Path

from app.db.session import SessionLocal
from app.models.chronic_issue import ChronicIssue, ChronicIssueConfidence, ChronicIssueSourceType
from app.services.embedding_service import get_embedding_provider

SEED_FILE = Path(__file__).parent / "chronic_issues_seed.json"


def _embedding_text(entry: dict) -> str:
    """Embedding için sembolik metin: belirti + olası neden, arama isabetini artırır."""
    return f"{entry['title']}. {entry['symptom']} {entry['probable_cause']}"


def load() -> None:
    entries = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    provider = get_embedding_provider()

    db = SessionLocal()
    try:
        inserted = 0
        for entry in entries:
            exists = (
                db.query(ChronicIssue)
                .filter(
                    ChronicIssue.brand == entry["brand"],
                    ChronicIssue.model == entry["model"],
                    ChronicIssue.title == entry["title"],
                )
                .first()
            )
            if exists:
                continue

            embedding = provider.embed(_embedding_text(entry))

            issue = ChronicIssue(
                brand=entry["brand"],
                model=entry["model"],
                engine_code=entry.get("engine_code"),
                year_from=entry.get("year_from"),
                year_to=entry.get("year_to"),
                title=entry["title"],
                symptom=entry["symptom"],
                probable_cause=entry["probable_cause"],
                estimated_cost_min_try=entry.get("estimated_cost_min_try"),
                estimated_cost_max_try=entry.get("estimated_cost_max_try"),
                source_type=ChronicIssueSourceType(entry["source_type"]),
                source_note=entry.get("source_note"),
                confidence=ChronicIssueConfidence(entry["confidence"]),
                verification_count=entry.get("verification_count", 0),
                embedding=embedding,
            )
            db.add(issue)
            inserted += 1

        db.commit()
        print(f"{inserted} yeni kronik arıza kaydı yüklendi (toplam {len(entries)} kayıt seed dosyasında).")
    finally:
        db.close()


if __name__ == "__main__":
    load()
