"""
Kademeli arac agacini uretir: marka -> model -> motor -> yil araligi.

SORUN

Eski agac duz bir yapiydi: marka -> {models: [...], engines: [...]}.
Motorlar MARKA seviyesinde tutuldugu ve yil bilgisi hic olmadigi icin
arayuzde su kombinasyonlar kurulabiliyordu:

    Chevrolet + 308 + 1.0 Boosterjet     (boyle bir arac yok)
    Suzuki Vitara + model yili 2030      (henuz uretilmedi)

Uc alan birbirinden bagimsizdi; kullanici herhangi bir uclu secebiliyordu.

COZUM

Agac ic ice: her modelin KENDI motorlari, her motorun KENDI uretim yili
araligi var. Arayuz kademeli secim yapar ve gecersiz kombinasyon
kurulamaz.

KAYNAK

Editoryal seed (seed/chronic_issues_seed.json). Iki sebeple:
  1. Turkiye pazari icin elle kurate edilmis -- NHTSA verisi ABD modelleri
     ve donanim adlari tasidigi icin agaci kirletirdi ("F-150", "SILVERADO").
  2. Her kaydinda year_from/year_to var; yil araligi baska yerden gelmiyor.

EKSIKLIK ve NEDEN KATI KISITLAMA YOK

Agac yalnizca hakkinda kaydimiz olan araclari kapsar. Ornegin Suzuki
Vitara icin seed'de 1.3 DDiS var ama gercekte satilan 1.4 Boosterjet yok.
Arayuz secimi agaca KATI baglasaydi, kullanici gercek aracini
soramayacakti. Bu yuzden arayuzde "listede yok" kacisi bulunur: agac
gecersiz kombinasyonu ZORLASTIRIR, mesru sorguyu ENGELLEMEZ.

Kullanim:
    python -m seed.build_car_tree_v2 --emit
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

SEED_DIR = Path(__file__).parent
SEED_FILE = SEED_DIR / "chronic_issues_seed.json"
TREE_FILE = SEED_DIR / "car_tree_v2.json"

REPO_ROOT = SEED_DIR.parent
TS_FILE = REPO_ROOT / "frontend" / "src" / "lib" / "car-tree.ts"
DART_FILE = REPO_ROOT / "mobile" / "lib" / "core" / "data" / "car_tree.dart"

HEADER_LINES = [
    "BU DOSYA OTOMATİK ÜRETİLMİŞTİR -- ELLE DÜZENLEMEYİN.",
    "Kaynak: seed/chronic_issues_seed.json",
    "Yeniden üretmek için: python -m seed.build_car_tree_v2 --emit",
    "",
    "Yapı: marka -> model -> motor -> [ilk yıl, son yıl]",
    "Web ve mobil aynı kaynaktan üretilir; iki ağaç tanım gereği aynıdır.",
]


def build_tree() -> dict[str, dict[str, dict[str, list[int]]]]:
    records = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    tree: dict[str, dict[str, dict[str, list[int]]]] = defaultdict(
        lambda: defaultdict(dict)
    )

    for record in records:
        brand = (record.get("brand") or "").strip()
        model = (record.get("model") or "").strip()
        engine = (record.get("engine_code") or "").strip()
        year_from = record.get("year_from")
        year_to = record.get("year_to")

        # Motor kodu ya da yil araligi olmayan kayit agaca giremez: eksik
        # bilgiyle kademeli secim kurulamaz ve arayuz "2013-?" gibi anlamsiz
        # bir aralik gosterirdi.
        if not (brand and model and engine and year_from and year_to):
            continue

        existing = tree[brand][model].get(engine)
        if existing:
            # Ayni motor birden fazla kayitta gecebilir; aralik BIRLESIMDIR.
            # Kesisim alsaydik, iki kaydin farkli nesilleri anlatmasi
            # durumunda gecerli yillari eleyebilirdik.
            year_from = min(existing[0], year_from)
            year_to = max(existing[1], year_to)
        tree[brand][model][engine] = [int(year_from), int(year_to)]

    # Sirali cikti: uretim deterministik olmali ki dosya farki yalnizca
    # gercek veri degistiginde olussun.
    return {
        brand: {
            model: dict(sorted(engines.items()))
            for model, engines in sorted(models.items())
        }
        for brand, models in sorted(tree.items())
    }


def _ts_header() -> str:
    return "\n".join(f"// {line}".rstrip() for line in HEADER_LINES)


def _dart_header() -> str:
    return "\n".join(f"// {line}".rstrip() for line in HEADER_LINES)


def emit_typescript(tree: dict[str, Any]) -> str:
    body = json.dumps(tree, ensure_ascii=False, indent=2)
    return f"""{_ts_header()}

/** Motorun üretim yılı aralığı: [ilk, son]. */
export type YearRange = readonly [number, number];

/** marka -> model -> motor -> yıl aralığı */
export type CarTree = Record<string, Record<string, Record<string, YearRange>>>;

export const CAR_TREE: CarTree = {body} as CarTree;

export const TREE_BRANDS: string[] = Object.keys(CAR_TREE);

export function modelsOf(brand: string): string[] {{
  return Object.keys(CAR_TREE[brand] ?? {{}});
}}

export function enginesOf(brand: string, model: string): string[] {{
  return Object.keys(CAR_TREE[brand]?.[model] ?? {{}});
}}

/** Motorun üretim yılları -- yeniden eskiye. Bilinmiyorsa boş dizi. */
export function yearsOf(brand: string, model: string, engine: string): number[] {{
  const range = CAR_TREE[brand]?.[model]?.[engine];
  if (!range) return [];
  const [from, to] = range;
  return Array.from({{ length: to - from + 1 }}, (_, i) => to - i);
}}
"""


def _dart_literal(value: Any, indent: int = 0) -> str:
    """
    Dart kaynak kodu uretir -- JSON DEGIL.

    json.dumps cift tirnak kullanir; Dart'in varsayilan lint kurali
    (prefer_single_quotes) bunu 400'den fazla uyariyla isaretliyordu.
    Uretilen dosya elle duzenlenmedigi icin uyarilari bastirmak yerine
    dogru bicimde uretmek daha temiz.
    """
    pad = "  " * indent
    inner = "  " * (indent + 1)
    if isinstance(value, dict):
        if not value:
            return "{}"
        items = ",\n".join(
            f"{inner}{_dart_string(k)}: {_dart_literal(v, indent + 1)}"
            for k, v in value.items()
        )
        return "{\n" + items + ",\n" + pad + "}"
    if isinstance(value, list):
        return "[" + ", ".join(_dart_literal(v, indent) for v in value) + "]"
    if isinstance(value, str):
        return _dart_string(value)
    return str(value)


def _dart_string(text: str) -> str:
    """Tek tirnakli Dart dizesi; icerideki tirnak ve ters bolu kacirilir."""
    escaped = text.replace("\\", "\\\\").replace("'", "\\'").replace("$", "\\$")
    return f"'{escaped}'"


def emit_dart(tree: dict[str, Any]) -> str:
    body = _dart_literal(tree)
    return f"""{_dart_header()}

/// marka -> model -> motor -> [ilk yil, son yil]
const Map<String, Map<String, Map<String, List<int>>>> carTree = {body};

List<String> get treeBrands => carTree.keys.toList();

List<String> modelsOf(String brand) =>
    (carTree[brand] ?? const {{}}).keys.toList();

List<String> enginesOf(String brand, String model) =>
    (carTree[brand]?[model] ?? const {{}}).keys.toList();

/// Motorun uretim yillari -- yeniden eskiye. Bilinmiyorsa bos liste.
List<int> yearsOf(String brand, String model, String engine) {{
  final range = carTree[brand]?[model]?[engine];
  if (range == null || range.length != 2) return const [];
  final from = range[0];
  final to = range[1];
  return [for (var y = to; y >= from; y--) y];
}}
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Kademeli araç ağacını üretir.")
    parser.add_argument("--emit", action="store_true", help="TS ve Dart dosyalarını yaz")
    args = parser.parse_args()

    tree = build_tree()
    TREE_FILE.write_text(
        json.dumps(tree, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    brands = len(tree)
    models = sum(len(m) for m in tree.values())
    engines = sum(len(e) for m in tree.values() for e in m.values())
    print(f"{brands} marka, {models} model, {engines} motor -> {TREE_FILE.name}")

    if not args.emit:
        print("(--emit verilmedi; TS/Dart yazılmadı)")
        return

    TS_FILE.parent.mkdir(parents=True, exist_ok=True)
    DART_FILE.parent.mkdir(parents=True, exist_ok=True)
    TS_FILE.write_text(emit_typescript(tree), encoding="utf-8")
    DART_FILE.write_text(emit_dart(tree), encoding="utf-8")
    print(f"  -> {TS_FILE.relative_to(REPO_ROOT)}")
    print(f"  -> {DART_FILE.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
