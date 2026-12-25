"""
Seed kayitlarinin kullaniciya gosterilen metinlerinde ic dosya yolu olmamali.

Neden: NHTSA'dan turetilen 8.831 kaydin aciklamasi kullaniciya
"seed/nhtsa_grouped.json dosyasinda incelenebilir" diyordu -- rapor
ekraninda bir ic dosya yolu. Ustelik o dosya artik depoda bile degil
(ham metinlerde maskelenemeyen kisi adlari vardi). Sablon duzeltildi;
bu test kayitlarin yeniden uretilmesiyle hatanin geri gelmesini yakalar.
"""
import json
from pathlib import Path

SEED_DIR = Path(__file__).resolve().parent.parent / "seed"
USER_FACING = ("title", "symptom", "probable_cause")


def _records():
    for name in ("chronic_issues_nhtsa.json", "chronic_issues_seed.json"):
        data = json.loads((SEED_DIR / name).read_text(encoding="utf-8"))
        items = data if isinstance(data, list) else data.get("issues", data.get("records", []))
        for item in items:
            if isinstance(item, dict):
                yield name, item


def test_seed_files_are_not_empty():
    # Bos kumede gezip yesil kalan test, olmayan testten beterdir.
    assert sum(1 for _ in _records()) > 1000


def test_user_facing_texts_contain_no_internal_paths():
    offenders = []
    for name, item in _records():
        for field in USER_FACING:
            text = item.get(field) or ""
            if "seed/" in text or ".json" in text:
                offenders.append((name, field, text[:80]))
    assert offenders == [], offenders[:3]
