"""
Aşama 1 -- NHTSA'dan ham şikayet verisini çekip gruplar.

NHTSA (ABD Karayolu Trafik Güvenliği İdaresi) dünyanın en büyük açık araç
şikayet veritabanıdır; API'si ücretsiz ve anahtarsızdır.

Kullanılan uç noktalar:
  /products/vehicle/makes?modelYear=Y&issueType=c   -> o yılın markaları
  /products/vehicle/models?modelYear=Y&make=X&issueType=c -> markanın modelleri
  /complaints/complaintsByVehicle?make&model&modelYear    -> şikayetler

Akış:
  1. Yıl aralığındaki her yıl için marka listesi çekilir, BRAND_MAP'te
     olmayanlar (Türkiye'de satılmayanlar) elenir.
  2. Her marka/yıl için model listesi çekilir. NHTSA model adları motor/donanım
     bilgisi de içerir ("S60 T5", "XC40 T4") -- bunu motor kodu olarak ayırıyoruz.
  3. Her model/yıl için şikayetler çekilir ve diske cache'lenir.
  4. Şikayetler (marka, model, motor, bileşen) dörtlüsüne göre gruplanır;
     eşik altındaki gruplar (varsayılan 3 şikayet) elenir.
  5. Sonuç seed/nhtsa_grouped.json dosyasına yazılır.

Her HTTP yanıtı seed/.nhtsa_cache/ altına kaydedilir; script yeniden
çalıştırıldığında cache'ten okur. Yani yarıda kesilirse kaldığı yerden devam
eder ve NHTSA sunucusunu gereksiz yormaz.

Kullanım:
    python -m seed.nhtsa_ingest                      # 2012-2024, tüm markalar
    python -m seed.nhtsa_ingest --years 2018-2022
    python -m seed.nhtsa_ingest --brands Ford,Toyota --years 2019-2020
    python -m seed.nhtsa_ingest --min-complaints 5

NOT: Bu script internet erişimi ister ve marka sayısına göre uzun sürebilir
(tüm markalar x 13 yıl ~ birkaç saat). Önce dar bir aralıkla deneyin.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import httpx

from seed.nhtsa_config import BRAND_MAP, SKIP_COMPONENTS, normalize_model
from seed.redact import redact_free_text

API_BASE = "https://api.nhtsa.gov"
CACHE_DIR = Path(__file__).parent / ".nhtsa_cache"
OUTPUT_FILE = Path(__file__).parent / "nhtsa_grouped.json"

# NHTSA rate limit belgelendirilmemiş; istekler arasına kısa bir bekleme
# koyarak nazik davranıyoruz.
REQUEST_DELAY_SECONDS = 0.35
REQUEST_TIMEOUT_SECONDS = 45.0


def _cache_path(kind: str, *parts: str) -> Path:
    safe = [re.sub(r"[^A-Za-z0-9_.-]+", "_", p) for p in parts]
    return CACHE_DIR / kind / ("__".join(safe) + ".json")


def _get_json(client: httpx.Client, url: str, params: dict, cache_key: tuple[str, ...]) -> dict:
    """Cache'li GET. Cache varsa ağa hiç çıkmaz."""
    path = _cache_path(*cache_key)
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            path.unlink()  # bozuk cache dosyası -- yeniden çek

    for attempt in range(3):
        try:
            response = client.get(url, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
            response.raise_for_status()
            data = response.json()
            break
        except (httpx.HTTPError, json.JSONDecodeError) as exc:
            if attempt == 2:
                print(f"    ! istek başarısız ({exc}), atlanıyor", file=sys.stderr)
                return {"count": 0, "results": []}
            time.sleep(2 ** attempt)
    else:  # pragma: no cover
        return {"count": 0, "results": []}

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    time.sleep(REQUEST_DELAY_SECONDS)
    return data


def fetch_makes(client: httpx.Client, year: int) -> list[str]:
    data = _get_json(
        client,
        f"{API_BASE}/products/vehicle/makes",
        {"modelYear": year, "issueType": "c"},
        ("makes", str(year)),
    )
    return [r["make"] for r in data.get("results", []) if r.get("make")]


def fetch_models(client: httpx.Client, year: int, make: str) -> list[str]:
    data = _get_json(
        client,
        f"{API_BASE}/products/vehicle/models",
        {"modelYear": year, "make": make, "issueType": "c"},
        ("models", str(year), make),
    )
    # NHTSA aynı modeli birden fazla kez dönebiliyor (bkz. 2019 Volvo XC60 T5)
    return sorted({r["model"] for r in data.get("results", []) if r.get("model")})


def fetch_complaints(client: httpx.Client, year: int, make: str, model: str) -> list[dict]:
    data = _get_json(
        client,
        f"{API_BASE}/complaints/complaintsByVehicle",
        {"make": make, "model": model, "modelYear": year},
        ("complaints", str(year), make, model),
    )
    return data.get("results", []) or []


def _split_model_and_engine(nhtsa_model: str, complaints: list[dict]) -> tuple[str, str | None]:
    """
    "S60 T5" -> ("S60", "T5")

    Temel model adını şikayet kaydındaki products[].productModel alanından
    alıyoruz (NHTSA orada donanım eki olmadan yazıyor); kalan kısım motor/
    donanım kodudur. Eşleşme bulunamazsa model adı olduğu gibi kullanılır.
    """
    base: str | None = None
    for complaint in complaints:
        for product in complaint.get("products") or []:
            candidate = (product.get("productModel") or "").strip()
            if candidate and nhtsa_model.upper().startswith(candidate.upper()):
                if base is None or len(candidate) > len(base):
                    base = candidate
    if not base:
        return nhtsa_model.strip(), None

    remainder = nhtsa_model[len(base):].strip()
    return base.strip(), (remainder or None)


def _components_of(complaint: dict) -> list[str]:
    """NHTSA 'components' alanı virgülle ayrılmış çoklu değer olabilir."""
    raw = (complaint.get("components") or "").strip()
    if not raw:
        return []
    return [c.strip().upper() for c in raw.split(",") if c.strip()]


def ingest(
    year_from: int,
    year_to: int,
    brands: set[str] | None,
    min_complaints: int,
) -> list[dict[str, Any]]:
    # (otorika_brand, otorika_model, engine, component) -> toplanan veriler
    groups: dict[tuple[str, str, str | None, str], dict[str, Any]] = defaultdict(
        lambda: {"complaints": [], "years": set(), "crash": 0, "fire": 0, "injuries": 0}
    )

    with httpx.Client(headers={"User-Agent": "Otorika/0.1 (research)"}) as client:
        for year in range(year_from, year_to + 1):
            makes = fetch_makes(client, year)
            targets = [m for m in makes if m.strip().upper() in BRAND_MAP]
            if brands:
                targets = [m for m in targets if BRAND_MAP[m.strip().upper()] in brands]

            print(f"[{year}] {len(targets)} marka işlenecek")
            for make in targets:
                otorika_brand = BRAND_MAP[make.strip().upper()]
                models = fetch_models(client, year, make)
                print(f"  {make}: {len(models)} model")

                for nhtsa_model in models:
                    complaints = fetch_complaints(client, year, make, nhtsa_model)
                    if not complaints:
                        continue

                    base_model, engine = _split_model_and_engine(nhtsa_model, complaints)
                    otorika_model = normalize_model(otorika_brand, base_model)

                    for complaint in complaints:
                        for component in _components_of(complaint):
                            if component in SKIP_COMPONENTS:
                                continue
                            bucket = groups[(otorika_brand, otorika_model, engine, component)]
                            summary = (complaint.get("summary") or "").strip()
                            if summary:
                                bucket["complaints"].append(summary)
                            bucket["years"].add(year)
                            bucket["crash"] += 1 if complaint.get("crash") else 0
                            bucket["fire"] += 1 if complaint.get("fire") else 0
                            bucket["injuries"] += int(complaint.get("numberOfInjuries") or 0)

    grouped: list[dict[str, Any]] = []
    for (brand, model, engine, component), data in groups.items():
        count = len(data["complaints"])
        if count < min_complaints:
            continue
        years = sorted(data["years"])
        grouped.append(
            {
                "brand": brand,
                "model": model,
                "engine_code": engine,
                "component": component,
                "complaint_count": count,
                "year_from": years[0],
                "year_to": years[-1],
                "crash_count": data["crash"],
                "fire_count": data["fire"],
                "injury_count": data["injuries"],
                # LLM adımına gönderilecek örnek şikayetler. En uzun 12 tanesini
                # alıyoruz -- uzun metinler genelde daha ayrıntılı ve teşhis
                # için daha bilgilendirici oluyor. Token maliyetini sınırlamak
                # için her biri 1200 karaktere kırpılır.
                # Kisisel veri maskesi -- bkz. seed/redact.py. Sikayet metni
                # tuketici tarafindan yazilir ve telefon/VIN/adres icerebilir.
                "sample_complaints": [
                    redact_free_text(text[:1200])
                    for text in sorted(data["complaints"], key=len, reverse=True)[:12]
                ],
            }
        )

    grouped.sort(key=lambda g: (-g["complaint_count"], g["brand"], g["model"]))
    return grouped


def main() -> None:
    parser = argparse.ArgumentParser(description="NHTSA şikayet verisini çeker ve gruplar.")
    parser.add_argument("--years", default="2012-2024", help="ör. 2018-2022")
    parser.add_argument("--brands", default="", help="virgülle ayrılmış Otorika marka adları")
    parser.add_argument("--min-complaints", type=int, default=3)
    parser.add_argument("--out", default=str(OUTPUT_FILE))
    args = parser.parse_args()

    match = re.fullmatch(r"(\d{4})\s*-\s*(\d{4})", args.years.strip())
    if not match:
        parser.error("--years formatı 'YYYY-YYYY' olmalı (ör. 2018-2022)")
    year_from, year_to = int(match.group(1)), int(match.group(2))

    brands = {b.strip() for b in args.brands.split(",") if b.strip()} or None

    grouped = ingest(year_from, year_to, brands, args.min_complaints)

    out_path = Path(args.out)
    out_path.write_text(json.dumps(grouped, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"\n{len(grouped)} arıza grubu bulundu "
        f"(en az {args.min_complaints} şikayet) -> {out_path}"
    )


if __name__ == "__main__":
    main()
