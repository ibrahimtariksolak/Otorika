"""
Aşama 3 -- Marka / model / motor ağacını tek kaynaktan üretir.

Sorun: `frontend/src/lib/car-data.ts` ve `mobile/lib/core/data/car_data.dart`
aynı veriyi iki ayrı yerde elle tutuyordu ve zaten kaymışlardı (web'de "Tofaş /
Şahin", mobilde ASCII "Tofas / Sahin"). İki listeden biri güncellenince diğeri
unutuluyordu.

Çözüm: `seed/car_tree.json` tek doğruluk kaynağıdır; bu script ondan hem TS hem
Dart dosyasını üretir. İkisi artık tanım gereği aynıdır.

Ayrıca NHTSA'dan keşfedilen modelleri ağaca ekleyebilir. NHTSA'nın model
listesi motor/donanım bilgisi de içerdiği için ("S60 T5", "XC40 T4") hem model
hem motor kodu tarafını zenginleştirir.

Kullanım:
    python -m seed.build_car_tree --emit
        car_tree.json -> car-data.ts + car_data.dart

    python -m seed.build_car_tree --merge-nhtsa --emit
        Önce NHTSA cache'inden keşfedilen modelleri car_tree.json'a ekler,
        sonra iki dosyayı üretir. (seed/nhtsa_ingest.py daha önce çalışmış
        olmalı -- cache'ten okur, ağa çıkmaz.)

    python -m seed.build_car_tree --merge-nhtsa --dry-run
        Neyin ekleneceğini gösterir, hiçbir dosyaya yazmaz.

Not: Birleştirme yalnızca EKLER, asla silmez. Elle küratörlüğü yapılmış
Türkiye pazarı listesi (Dacia, Opel, Peugeot gibi ABD'de satılmayan markalar
dahil) hiçbir zaman kaybolmaz.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from seed.nhtsa_config import BRAND_MAP, normalize_model

SEED_DIR = Path(__file__).parent
CAR_TREE_FILE = SEED_DIR / "car_tree.json"
NHTSA_MODELS_CACHE = SEED_DIR / ".nhtsa_cache" / "models"

REPO_ROOT = SEED_DIR.parent
TS_OUTPUT = REPO_ROOT / "frontend" / "src" / "lib" / "car-data.ts"
DART_OUTPUT = REPO_ROOT / "mobile" / "lib" / "core" / "data" / "car_data.dart"

GENERATED_BANNER_TS = """// BU DOSYA OTOMATİK ÜRETİLMİŞTİR -- ELLE DÜZENLEMEYİN.
// Kaynak: seed/car_tree.json
// Yeniden üretmek için: python -m seed.build_car_tree --emit
//
// Mobil taraftaki karşılığı (mobile/lib/core/data/car_data.dart) aynı
// kaynaktan üretilir; iki liste tanım gereği birebir aynıdır.
"""

GENERATED_BANNER_DART = """// BU DOSYA OTOMATİK ÜRETİLMİŞTİR -- ELLE DÜZENLEMEYİN.
// Kaynak: seed/car_tree.json
// Yeniden üretmek için: python -m seed.build_car_tree --emit
//
// Web tarafındaki karşılığı (frontend/src/lib/car-data.ts) aynı kaynaktan
// üretilir; iki liste tanım gereği birebir aynıdır.
"""


def load_tree() -> dict[str, dict[str, list[str]]]:
    return json.loads(CAR_TREE_FILE.read_text(encoding="utf-8"))


def save_tree(tree: dict) -> None:
    CAR_TREE_FILE.write_text(json.dumps(tree, ensure_ascii=False, indent=2), encoding="utf-8")


def _split_model_and_trim(nhtsa_model: str, known_models: list[str]) -> tuple[str, str | None]:
    """
    "S60 T5" -> ("S60", "T5") -- ancak yalnızca "S60" zaten bilinen bir modelse.

    Bilinen model listesiyle eşleşme aranmasının sebebi: NHTSA'da "MODEL 3" gibi
    içinde boşluk olan gerçek model adları da var; körlemesine son kelimeyi
    donanım sanmak "Model" + "3" gibi saçma bir ayrıştırmaya yol açardı.
    """
    cleaned = re.sub(r"\s+", " ", nhtsa_model).strip()
    for candidate in sorted(known_models, key=len, reverse=True):
        if cleaned.upper() == candidate.upper():
            return candidate, None
        if cleaned.upper().startswith(candidate.upper() + " "):
            return candidate, cleaned[len(candidate):].strip() or None
    # Bilinen bir modele oturmadı -- adı olduğu gibi bırakıyoruz. .title()
    # KULLANILMAZ, çünkü "V90 CC" -> "V90 Cc" gibi bozulmalara yol açar.
    return cleaned, None


def merge_nhtsa(tree: dict, verbose: bool = True) -> dict[str, dict[str, list[str]]]:
    """NHTSA model cache'ini ağaca ekler. Döndürdüğü sözlük: eklenenlerin raporu."""
    if not NHTSA_MODELS_CACHE.exists():
        raise SystemExit(
            f"HATA: {NHTSA_MODELS_CACHE} yok.\n"
            "Önce `python -m seed.nhtsa_ingest` çalıştırın (cache'i o oluşturur)."
        )

    added: dict[str, dict[str, list[str]]] = {}

    for cache_file in sorted(NHTSA_MODELS_CACHE.glob("*.json")):
        try:
            data = json.loads(cache_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue

        for row in data.get("results", []):
            make = (row.get("make") or "").strip().upper()
            raw_model = (row.get("model") or "").strip()
            if not make or not raw_model or make not in BRAND_MAP:
                continue

            brand = BRAND_MAP[make]
            entry = tree.setdefault(brand, {"models": [], "engines": []})

            base, trim = _split_model_and_trim(raw_model, entry["models"])
            model = normalize_model(brand, base)

            report = added.setdefault(brand, {"models": [], "engines": []})
            if model not in entry["models"]:
                entry["models"].append(model)
                report["models"].append(model)
            if trim and trim not in entry["engines"]:
                entry["engines"].append(trim)
                report["engines"].append(trim)

    for brand in tree:
        tree[brand]["models"] = sorted(set(tree[brand]["models"]), key=str.casefold)
        tree[brand]["engines"] = sorted(set(tree[brand]["engines"]), key=str.casefold)

    if verbose:
        total_m = sum(len(v["models"]) for v in added.values())
        total_e = sum(len(v["engines"]) for v in added.values())
        print(f"NHTSA'dan eklenen: {total_m} model, {total_e} motor/donanım kodu")
        for brand in sorted(added):
            if added[brand]["models"] or added[brand]["engines"]:
                print(
                    f"  {brand}: +{len(added[brand]['models'])} model, "
                    f"+{len(added[brand]['engines'])} motor"
                )
    return added


def _ts_literal(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _dart_literal(value: str) -> str:
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _needs_quotes_ts(key: str) -> bool:
    """TS'de yalnızca geçerli tanımlayıcılar tırnaksız yazılabilir."""
    return not re.fullmatch(r"[A-Za-z_$][A-Za-z0-9_$]*", key)


def emit_ts(tree: dict) -> str:
    lines = [GENERATED_BANNER_TS, "export const CAR_MODELS: Record<string, string[]> = {"]
    for brand in sorted(tree, key=str.casefold):
        key = _ts_literal(brand) if _needs_quotes_ts(brand) else brand
        values = ", ".join(_ts_literal(m) for m in tree[brand]["models"])
        lines.append(f"  {key}: [{values}],")
    lines.append("};")
    lines.append("")
    lines.append("export const ENGINE_CODES: Record<string, string[]> = {")
    for brand in sorted(tree, key=str.casefold):
        key = _ts_literal(brand) if _needs_quotes_ts(brand) else brand
        values = ", ".join(_ts_literal(e) for e in tree[brand]["engines"])
        lines.append(f"  {key}: [{values}],")
    lines.append("};")
    lines.append("")
    lines.append(
        "export const CAR_BRANDS: string[] = Object.keys(CAR_MODELS).sort((a, b) =>\n"
        '  a.localeCompare(b, "tr")\n'
        ");"
    )
    lines.append("")
    lines.append(
        "export const ALL_MODELS: string[] = Array.from(\n"
        "  new Set(Object.values(CAR_MODELS).flat())\n"
        ').sort((a, b) => a.localeCompare(b, "tr"));'
    )
    lines.append("")
    lines.append(
        "export const ALL_ENGINE_CODES: string[] = Array.from(\n"
        "  new Set(Object.values(ENGINE_CODES).flat())\n"
        ').sort((a, b) => a.localeCompare(b, "tr"));'
    )
    lines.append("")
    return "\n".join(lines)


def emit_dart(tree: dict) -> str:
    lines = [GENERATED_BANNER_DART, "const Map<String, List<String>> carModels = {"]
    for brand in sorted(tree, key=str.casefold):
        values = ", ".join(_dart_literal(m) for m in tree[brand]["models"])
        lines.append(f"  {_dart_literal(brand)}: [{values}],")
    lines.append("};")
    lines.append("")
    lines.append("const Map<String, List<String>> engineCodes = {")
    for brand in sorted(tree, key=str.casefold):
        values = ", ".join(_dart_literal(e) for e in tree[brand]["engines"])
        lines.append(f"  {_dart_literal(brand)}: [{values}],")
    lines.append("};")
    lines.append("")
    lines.append("final List<String> carBrands = carModels.keys.toList()..sort();")
    lines.append("")
    lines.append(
        "final List<String> allModels =\n"
        "    carModels.values.expand((m) => m).toSet().toList()..sort();"
    )
    lines.append("")
    lines.append(
        "final List<String> allEngineCodes =\n"
        "    engineCodes.values.expand((e) => e).toSet().toList()..sort();"
    )
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Marka/model/motor ağacını üretir.")
    parser.add_argument("--merge-nhtsa", action="store_true", help="NHTSA cache'ini ağaca ekle")
    parser.add_argument("--emit", action="store_true", help="TS ve Dart dosyalarını yaz")
    parser.add_argument("--dry-run", action="store_true", help="hiçbir dosyaya yazma")
    args = parser.parse_args()

    if not args.merge_nhtsa and not args.emit:
        parser.error("--merge-nhtsa ve/veya --emit vermelisiniz.")

    tree = load_tree()
    before = sum(len(v["models"]) for v in tree.values())

    if args.merge_nhtsa:
        merge_nhtsa(tree)
        if not args.dry_run:
            save_tree(tree)

    after = sum(len(v["models"]) for v in tree.values())
    print(f"\nAğaç: {len(tree)} marka, {after} model (önce {before}).")

    if args.emit:
        if args.dry_run:
            print("[dry-run] TS ve Dart dosyaları yazılmadı.")
            return
        TS_OUTPUT.write_text(emit_ts(tree), encoding="utf-8")
        DART_OUTPUT.write_text(emit_dart(tree), encoding="utf-8")
        print(f"Yazıldı: {TS_OUTPUT}")
        print(f"Yazıldı: {DART_OUTPUT}")


if __name__ == "__main__":
    main()
