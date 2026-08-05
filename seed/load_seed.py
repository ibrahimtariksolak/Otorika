"""
Kronik arıza seed verisini veritabanına yükler ve her kayıt için embedding
üretip pgvector kolonuna yazar.

Birden fazla kaynak dosyası desteklenir -- seed/ klasöründeki
`chronic_issues*.json` desenine uyan TÜM dosyalar okunur:

    chronic_issues_seed.json    -> elle yazılmış editoryel kayıtlar
    chronic_issues_nhtsa.json   -> NHTSA'dan türetilmiş kayıtlar
                                   (bkz. seed/nhtsa_ingest.py + nhtsa_to_seed.py)

Böylece yeni bir veri kaynağı eklendiğinde bu script'i değiştirmeye gerek
kalmaz; sadece uygun isimde bir JSON dosyası bırakmak yeterlidir.

Aynı kayıt iki kez yüklenmez: (brand, model, title) üçlüsü zaten varsa atlanır.
Bu kontrol hem dosya içi hem dosyalar arası tekrarları eler.

Kullanım:
    python -m seed.load_seed
    python -m seed.load_seed --only chronic_issues_nhtsa.json
    python -m seed.load_seed --dry-run     # veritabanına yazmadan sadece raporla

Not: Bu script'i çalıştırmadan önce migration'ların uygulanmış olması gerekir:
    alembic upgrade head
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.db.session import SessionLocal
from app.models.chronic_issue import ChronicIssue, ChronicIssueConfidence, ChronicIssueSourceType
from app.services.embedding_service import get_embedding_provider

SEED_DIR = Path(__file__).parent
SEED_GLOB = "chronic_issues*.json"

REQUIRED_FIELDS = (
    "brand",
    "model",
    "title",
    "symptom",
    "probable_cause",
    "source_type",
    "confidence",
)


def _embedding_text(entry: dict) -> str:
    """Embedding için sembolik metin: belirti + olası neden, arama isabetini artırır."""
    return f"{entry['title']}. {entry['symptom']} {entry['probable_cause']}"


def discover_files(only: str | None) -> list[Path]:
    if only:
        path = SEED_DIR / only
        if not path.exists():
            raise SystemExit(f"HATA: {path} bulunamadı.")
        return [path]
    return sorted(SEED_DIR.glob(SEED_GLOB))


def read_entries(path: Path) -> list[dict]:
    """
    Bir seed dosyasını okur ve geçerli kayıtları döndürür.

    nhtsa_to_seed.py, LLM'in "bu tutarlı bir arıza değil" dediği grupları da
    dosyaya `{"_source_key": ..., "_skipped": true}` olarak yazar (aynı grubun
    tekrar LLM'e gönderilip para harcamaması için). Bunlar burada elenir.
    """
    raw = json.loads(path.read_text(encoding="utf-8"))
    entries: list[dict] = []
    for item in raw:
        if item.get("_skipped"):
            continue
        missing = [field for field in REQUIRED_FIELDS if not item.get(field)]
        if missing:
            print(f"  ! eksik alan {missing}, kayıt atlandı: {item.get('title', '?')}")
            continue
        entries.append(item)
    return entries


def load(
    only: str | None = None,
    dry_run: bool = False,
    replace_source: str | None = None,
) -> None:
    files = discover_files(only)
    if not files:
        raise SystemExit(f"HATA: {SEED_DIR} içinde '{SEED_GLOB}' deseninde dosya yok.")

    all_entries: list[dict] = []
    for path in files:
        entries = read_entries(path)
        print(f"{path.name}: {len(entries)} kayıt")
        all_entries.extend(entries)

    if dry_run:
        by_source: dict[str, int] = {}
        for entry in all_entries:
            by_source[entry["source_type"]] = by_source.get(entry["source_type"], 0) + 1
        print(f"\n[dry-run] Toplam {len(all_entries)} kayıt. Kaynağa göre: {by_source}")
        return

    provider = get_embedding_provider()
    db = SessionLocal()
    if replace_source:
        # Bir kaynağın kayıtlarını baştan yüklemek için. Başlık biçimi ya da
        # şablon metni değiştiğinde eski kayıtlar yeni anahtarla eşleşmez ve
        # yan yana kopya birikir; bu bayrak temiz yeniden yükleme sağlar.
        #
        # Yalnızca otomatik üretilen kaynaklar için güvenlidir -- editoryal
        # ve topluluk kayıtları elle üretildiği için yeniden oluşturulamaz.
        if replace_source in ("editorial", "community", "official"):
            raise SystemExit(
                f"HATA: '{replace_source}' kayıtları elle üretilir ve yeniden "
                "oluşturulamaz; silinmesi veri kaybı olur."
            )
        # Geçersiz değer için ham ValueError yerine anlaşılır mesaj:
        # bu bayrak VERİ SİLER, dolayısıyla yazım hatasında kullanıcının ne
        # yazması gerektiğini görmesi gerekir.
        try:
            source_enum = ChronicIssueSourceType(replace_source)
        except ValueError:
            valid = ", ".join(
                t.value
                for t in ChronicIssueSourceType
                if t.value not in ("editorial", "community", "official")
            )
            raise SystemExit(
                f"HATA: '{replace_source}' geçerli bir kaynak tipi değil.\n"
                f"Yeniden yüklenebilir kaynaklar: {valid}"
            ) from None
        removed = (
            db.query(ChronicIssue)
            .filter(ChronicIssue.source_type == source_enum)
            .delete(synchronize_session=False)
        )
        db.commit()
        print(f"[replace-source] {removed} adet '{replace_source}' kaydı silindi.")
    try:
        # Mevcut kayıtları tek sorguda çekip bellekte kontrol ediyoruz.
        # Eskiden her kayıt için ayrı bir SELECT atılıyordu (N sorgu);
        # binlerce kayıtlı NHTSA seed'inde bu kabul edilemez derecede yavaştı.
        #
        # ANAHTAR MOTOR KODUNU İÇERMELİ. Eskiden (marka, model, başlık)
        # kullanılıyordu ve aynı modelin farklı motor varyantları -- "Corolla
        # 1.8" ile "Corolla LE" -- aynı anahtara düşüp ikincisi SESSİZCE
        # atlanıyordu. NHTSA seed'inde 9.252 gruptan ~1.700'ü bu yüzden
        # veritabanına hiç girmedi ve sayaç bunları "zaten mevcuttu" diye
        # raporladığı için hata görünmez kaldı.
        #
        # Motor kodu, farklı arıza profiline sahip ayrı bir araç demektir;
        # tekilleştirmenin parçası olmak zorunda.
        existing: set[tuple[str, str, str | None, str]] = set(
            db.query(
                ChronicIssue.brand,
                ChronicIssue.model,
                ChronicIssue.engine_code,
                ChronicIssue.title,
            ).all()
        )

        inserted = 0
        skipped = 0
        for entry in all_entries:
            key = (
                entry["brand"],
                entry["model"],
                entry.get("engine_code"),
                entry["title"],
            )
            if key in existing:
                skipped += 1
                continue
            existing.add(key)  # aynı çalıştırmadaki tekrarları da ele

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
                embedding=provider.embed(_embedding_text(entry)),
            )
            db.add(issue)
            inserted += 1

            # Büyük seed dosyalarında belleği şişirmemek için aralıklı flush.
            if inserted % 200 == 0:
                db.flush()
                print(f"  ... {inserted} kayıt hazırlandı")

        db.commit()
        print(
            f"\n{inserted} yeni kronik arıza kaydı yüklendi "
            f"({skipped} kayıt zaten mevcuttu, {len(all_entries)} kayıt tarandı)."
        )
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Kronik arıza seed verisini yükler.")
    parser.add_argument("--only", default=None, help="yalnızca bu dosyayı yükle")
    parser.add_argument("--dry-run", action="store_true", help="veritabanına yazma, sadece raporla")
    parser.add_argument(
        "--replace-source",
        default=None,
        help=(
            "bu kaynağa ait mevcut kayıtları önce sil (ör. nhtsa). "
            "Yalnızca otomatik üretilen kaynaklar için; editorial/community/"
            "official elle üretildiği için reddedilir."
        ),
    )
    args = parser.parse_args()
    load(only=args.only, dry_run=args.dry_run, replace_source=args.replace_source)


if __name__ == "__main__":
    main()
