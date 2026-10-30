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

from seed.nhtsa_config import is_canonicalized_brand, is_passenger_car

SEED_DIR = Path(__file__).parent
EDITORIAL_FILE = SEED_DIR / "chronic_issues_seed.json"
SEED_GLOB = "chronic_issues*.json"
TREE_FILE = SEED_DIR / "car_tree_v2.json"

REPO_ROOT = SEED_DIR.parent
TS_FILE = REPO_ROOT / "frontend" / "src" / "lib" / "car-tree.ts"
DART_FILE = REPO_ROOT / "mobile" / "lib" / "core" / "data" / "car_tree.dart"

HEADER_LINES = [
    "BU DOSYA OTOMATİK ÜRETİLMİŞTİR -- ELLE DÜZENLEMEYİN.",
    "Kaynak: seed/chronic_issues*.json (tüm veri kaynakları)",
    "Yeniden üretmek için: python -m seed.build_car_tree_v2 --emit",
    "",
    "Yapı: marka -> model -> { years: [ilk, son], engines: { motor: [ilk, son] } }",
    "Web ve mobil aynı kaynaktan üretilir; iki ağaç tanım gereği aynıdır.",
]


#: Sesli harf iceren bir kelime SOYLENEBILIR bir kelimedir; icermeyen
#: bir harf dizisi kisaltmadir. Ayrimi bu belirliyor.
_VOWELS = frozenset("AEIOUÂÎÛ")


def _pretty_token(token: str) -> str:
    """
    Tek bir kelimeyi duzgun yazima cevirir -- model adlarini BOZMADAN.

    Duz `.title()` kullanamayiz: "RAV4" -> "Rav4", "CR-V" -> "Cr-V",
    "BMW" -> "Bmw" olurdu. Model adi kullanicinin aracini tanidigi metin;
    bozmak, listede aradigini bulamamasi demek.

    Iki kural, sirayla:
      1. Rakam iceriyorsa oldugu gibi kalir  -> RAV4, F-150, ID.4, i20
      2. Sesli harf YOKSA kisaltmadir, buyuk kalir -> BMW, MG, CR, HR, V, Y

    Uzunluga bakan bir kural denendi ve YANLISTI: "SANTA FE" -> "Santa FE"
    uretiyordu, cunku "FE" iki harf. Sesli harf kurali bunu dogru cozuyor
    ("FE" sesli iceriyor -> "Fe"), ayrica "BMW"yi de koruyor.
    """
    parts = []
    for part in token.split("-"):
        if not part:
            parts.append(part)
        elif any(ch.isdigit() for ch in part):
            parts.append(part)
        elif not (set(part.upper()) & _VOWELS):
            parts.append(part.upper())
        else:
            parts.append(part.capitalize())
    return "-".join(parts)


def _pretty(name: str) -> str:
    return " ".join(_pretty_token(t) for t in name.split())


def _read(path: Path) -> list[dict]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [r for r in raw if not r.get("_skipped")]


def _canonical_names(
    all_records: list[dict], editorial: list[dict]
) -> dict[tuple[str, str], tuple[str, str]]:
    """
    Ayni araca ait farkli yazimlari TEK bir yazimda birlestirir.

    Gerekli cunku NHTSA marka/model adlarini BUYUK HARF yaziyor, editoryal
    seed ise duzgun yazimla. Sonuc: 31 model veritabaninda iki ayri metin
    olarak duruyordu ("FOCUS" ve "Focus"). Arama `ilike` oldugu icin
    calisiyordu ama secim agaci ikisini ayri model saniyordu.

    Editoryal yazim KAZANIR: elle yazildigi icin dogru olma ihtimali en
    yuksek olan o. Yoksa `_pretty` devreye girer.
    """
    editorial_names = {
        (r["brand"].strip().lower(), (r.get("model") or "").strip().lower()):
            (r["brand"].strip(), (r.get("model") or "").strip())
        for r in editorial
        if r.get("brand") and r.get("model")
    }

    canonical: dict[tuple[str, str], tuple[str, str]] = {}
    for record in all_records:
        brand = (record.get("brand") or "").strip()
        model = (record.get("model") or "").strip()
        if not (brand and model):
            continue
        key = (brand.lower(), model.lower())
        if key in canonical:
            continue
        if key in editorial_names:
            canonical[key] = editorial_names[key]
            continue
        # BMW ve Mercedes'te model adi seed uretilirken zaten NIHAI bicime
        # getirildi (bkz. nhtsa_config.canonical_model). Uzerine kendi
        # yazim duzeltmemizi uygularsak "iX" -> "Ix", "CLA" -> "Cla" olur.
        pretty_model = model if is_canonicalized_brand(brand) else _pretty(model)
        canonical[key] = (_pretty(brand), pretty_model)
    return canonical


def _merge_range(current: list[int] | None, year_from: int, year_to: int) -> list[int]:
    """Yil araliklarini BIRLESTIRIR -- kesismez.

    Kesisim alsaydik, iki kaydin farkli nesilleri anlatmasi durumunda
    gecerli yillari eleyebilirdik.
    """
    if current is None:
        return [int(year_from), int(year_to)]
    return [min(current[0], int(year_from)), max(current[1], int(year_to))]


def build_tree() -> dict[str, dict[str, dict[str, Any]]]:
    """
    Kademeli secim agaci: marka -> model -> { years, engines }.

    SEVIYELER FARKLI KAYNAKLARDAN GELIR -- ve bu bilincli.

    Model ve yil seviyesi TUM kaynaklardan uretilir. Eskiden yalnizca
    editoryal seed okunuyordu ve sonuc su oldu: veritabaninda Turkiye
    pazari markalarinda 548 model varken secim listesinde 121 model
    goruluyordu. Kullanici arabasini listede bulamadigi icin rapor
    "calismiyor" gibi gorunuyordu.

    Motor seviyesi ise YALNIZCA editoryal seed'den gelir. NHTSA'nin motor
    alani ABD donanim adi tasiyor ("SD", "SPORT", "1500", "HYBRID"); bunlari
    Turkiye'deki bir kullaniciya motor secenegi diye sunmak anlamsiz olurdu.
    Editoryal motoru olmayan modelde motor listesi BOS kalir ve arayuz alani
    serbest birakir -- motor filtresi artik bos degeri "tum motorlar" olarak
    yorumluyor, dolayisiyla bu bilgi kaybi degil.
    """
    files = sorted(SEED_DIR.glob(SEED_GLOB))
    all_records: list[dict] = []
    for path in files:
        all_records.extend(_read(path))
    editorial = _read(EDITORIAL_FILE)

    canonical = _canonical_names(all_records, editorial)

    model_years: dict[tuple[str, str], list[int]] = {}
    engines: dict[tuple[str, str], dict[str, list[int]]] = defaultdict(dict)

    for record in all_records:
        brand = (record.get("brand") or "").strip()
        model = (record.get("model") or "").strip()
        year_from = record.get("year_from")
        year_to = record.get("year_to")
        # Yil araligi olmayan kayit agaca giremez: arayuz "2013-?" gibi
        # anlamsiz bir aralik gosterirdi.
        if not (brand and model and year_from and year_to):
            continue
        if not is_passenger_car(brand, model):
            continue
        key = canonical[(brand.lower(), model.lower())]
        model_years[key] = _merge_range(model_years.get(key), year_from, year_to)

    for record in editorial:
        brand = (record.get("brand") or "").strip()
        model = (record.get("model") or "").strip()
        engine = (record.get("engine_code") or "").strip()
        year_from = record.get("year_from")
        year_to = record.get("year_to")
        if not (brand and model and engine and year_from and year_to):
            continue
        key = canonical[(brand.lower(), model.lower())]
        engines[key][engine] = _merge_range(
            engines[key].get(engine), year_from, year_to
        )

    tree: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    for (brand, model), years in model_years.items():
        tree[brand][model] = {
            "years": years,
            "engines": dict(sorted(engines.get((brand, model), {}).items())),
        }

    # Sirali cikti: uretim deterministik olmali ki dosya farki yalnizca
    # gercek veri degistiginde olussun.
    return {
        brand: dict(sorted(models.items()))
        for brand, models in sorted(tree.items())
    }


def _ts_header() -> str:
    return "\n".join(f"// {line}".rstrip() for line in HEADER_LINES)


def _dart_header() -> str:
    return "\n".join(f"// {line}".rstrip() for line in HEADER_LINES)


def emit_typescript(tree: dict[str, Any]) -> str:
    body = json.dumps(tree, ensure_ascii=False, indent=2)
    return f"""{_ts_header()}

/** Üretim yılı aralığı: [ilk, son]. */
export type YearRange = readonly [number, number];

export interface ModelEntry {{
  /** Modelin tamamı için bilinen yıl aralığı. */
  years: YearRange;
  /**
   * Motor seçenekleri. BOŞ OLABİLİR: motor adları yalnızca editoryal
   * seed'den gelir, çünkü NHTSA'nın motor alanı ABD donanım adı taşır
   * ("SD", "SPORT", "1500"). Boşsa arayüz motor alanını serbest bırakmalı.
   */
  engines: Record<string, YearRange>;
}}

/** marka -> model -> {{ years, engines }} */
export type CarTree = Record<string, Record<string, ModelEntry>>;

export const CAR_TREE: CarTree = {body} as CarTree;

export const TREE_BRANDS: string[] = Object.keys(CAR_TREE);

export function modelsOf(brand: string): string[] {{
  return Object.keys(CAR_TREE[brand] ?? {{}});
}}

/** Motor seçenekleri -- boş dizi dönebilir, bu normaldir. */
export function enginesOf(brand: string, model: string): string[] {{
  return Object.keys(CAR_TREE[brand]?.[model]?.engines ?? {{}});
}}

/**
 * Üretim yılları -- yeniden eskiye.
 *
 * Motor verilirse ve BİLİNİYORSA o motorun aralığı, aksi hâlde modelin
 * aralığı kullanılır. Motoru bilinmeyen bir seçim yıl listesini boşaltmamalı;
 * yoksa kullanıcı yıl bile seçemezdi.
 */
export function yearsOf(brand: string, model: string, engine?: string): number[] {{
  const entry = CAR_TREE[brand]?.[model];
  if (!entry) return [];
  const range = (engine ? entry.engines[engine] : undefined) ?? entry.years;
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
    # Dart'a IKI AYRI harita olarak veriyoruz.
    #
    # JSON'daki {"years": [...], "engines": {...}} karisik bir sozluk;
    # Dart'ta bunun tipi Map<String, Object> olur ve her okumada cast
    # gerekir. Iki homojen harita, tip guvenli ve okunur kod uretir.
    years = {
        brand: {model: entry["years"] for model, entry in models.items()}
        for brand, models in tree.items()
    }
    engines = {
        brand: {
            model: entry["engines"]
            for model, entry in models.items()
            if entry["engines"]
        }
        for brand, models in tree.items()
    }
    engines = {b: m for b, m in engines.items() if m}

    return f"""{_dart_header()}

/// marka -> model -> [ilk yil, son yil]  (TUM veri kaynaklarindan)
const Map<String, Map<String, List<int>>> carModelYears = {_dart_literal(years)};

/// marka -> model -> motor -> [ilk yil, son yil]
///
/// YALNIZCA editoryal seed'den gelir; bircok model burada HIC YOK. NHTSA'nin
/// motor alani ABD donanim adi tasidigi icin ("SD", "SPORT", "1500")
/// Turkiye'deki kullaniciya motor secenegi diye sunulamaz. Motoru olmayan
/// modelde arayuz alani serbest birakir.
const Map<String, Map<String, Map<String, List<int>>>> carEngines =
    {_dart_literal(engines)};

List<String> get treeBrands => carModelYears.keys.toList();

List<String> modelsOf(String brand) =>
    (carModelYears[brand] ?? const {{}}).keys.toList();

/// Motor secenekleri -- BOS liste donebilir, bu normaldir.
List<String> enginesOf(String brand, String model) =>
    (carEngines[brand]?[model] ?? const {{}}).keys.toList();

/// Uretim yillari -- yeniden eskiye.
///
/// Motor verilirse ve BILINIYORSA o motorun araligi, aksi hâlde modelin
/// araligi kullanilir. Motoru bilinmeyen bir secim yil listesini
/// bosaltmamali; yoksa kullanici yil bile secemezdi.
List<int> yearsOf(String brand, String model, [String? engine]) {{
  final range = (engine == null ? null : carEngines[brand]?[model]?[engine]) ??
      carModelYears[brand]?[model];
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
    engines = sum(
        len(entry["engines"]) for m in tree.values() for entry in m.values()
    )
    with_engine = sum(
        1 for m in tree.values() for entry in m.values() if entry["engines"]
    )
    print(f"{brands} marka, {models} model, {engines} motor -> {TREE_FILE.name}")
    # Motorsuz model NORMAL, ama orani gorunur olmali: motor listesi
    # yalnizca editoryal seed'den geliyor ve o dosya 285 kayit.
    print(f"  motor seçeneği olan model: {with_engine}/{models}")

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
