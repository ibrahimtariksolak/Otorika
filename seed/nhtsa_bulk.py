"""
Aşama 1 (hızlı yol) -- NHTSA toplu şikayet dosyasından arıza grupları çıkarır.

`nhtsa_ingest.py` ile AYNI çıktıyı üretir (seed/nhtsa_grouped.json), bu yüzden
2. aşama (`nhtsa_to_seed.py`) hiç değişmeden çalışır. Fark yalnızca veriye
nasıl ulaşıldığında:

    nhtsa_ingest : marka x model x yıl için binlerce HTTP isteği -> saatler
    nhtsa_bulk   : tek bir ZIP indirme (~400 MB açılmış) -> dakikalar

Toplu dosya 1995'ten bugüne TÜM şikayetleri içerir; API'nin sayfalama ve
rate limit sınırları yoktur. Marka/model listesini önce keşfetmek de
gerekmez -- dosyada zaten her şey var, biz süzeriz.

Lisans: NHTSA şikayet veri seti ABD federal hükümeti tarafından "us-pd"
(ABD kamu malı) olarak yayımlanır. Ticari kullanım dahil serbesttir.

KİŞİSEL VERİ UYARISI -- bu hattın en önemli tasarım kararı:
Toplu dosya, API'nin döndürmediği kişisel veriler içerir: şikayetçinin
şehri/eyaleti (13-14), aracın VIN'inin ilk 11 hanesi (15), bayi adı ve
telefonu (41-45), araç kullanıcısının adı (51). Bu alanlar OKUNMAZ ve
hiçbir yere yazılmaz -- ayrıştırma sırasında düşürülür. KVKK/GDPR açısından
"veriyi topladık ama kullanmadık" savunulabilir bir konum değildir; hiç
almamak gerekir.

Kullanım:
    python -m seed.nhtsa_bulk --download            # ZIP'i indir + işle
    python -m seed.nhtsa_bulk --file FLAT_CMPL.txt  # elde indirilmiş dosyayı işle
    python -m seed.nhtsa_bulk --file X.txt --years 2012-2024 --min-complaints 5
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterator

from seed.nhtsa_config import (
    BRAND_MAP,
    SKIP_COMPONENTS,
    normalize_model,
    split_model_and_engine,
)
from seed.redact import redact_free_text, redaction_report

BULK_URL = "https://static.nhtsa.gov/odi/ffdd/cmpl/FLAT_CMPL.zip"
OUTPUT_FILE = Path(__file__).parent / "nhtsa_grouped.json"
DOWNLOAD_DIR = Path(__file__).parent / ".nhtsa_cache"

# --------------------------------------------------------------------------
# Alan konumları (CMPL.txt, 30 Nisan 2026 sürümü)
# --------------------------------------------------------------------------
#
# Dosya TAB ile ayrılmış ve BAŞLIK SATIRI YOKTUR; alanlar yalnızca sıraya
# göre bulunur. Bu yüzden indisleri isimlendirip tek yerde topluyoruz --
# NHTSA yeni alan eklerse (Nisan 2026'da 50-51 eklendi) yalnızca burası
# güncellenir.
#
# Bilerek OKUNMAYAN alanlar (kişisel veri): 13 CITY, 14 STATE, 15 VIN,
# 41-45 DEALER_*, 51 VEHICLE_OPERATOR. Aşağıda hiç yer almıyorlar.
F_MAKE = 3          # MAKETXT
F_MODEL = 4         # MODELTXT
F_YEAR = 5          # YEARTXT
F_CRASH = 6         # CRASH  (Y/N)
F_FIRE = 8          # FIRE   (Y/N)
F_INJURED = 9       # INJURED
F_DEATHS = 10       # DEATHS
F_COMPONENT = 11    # COMPDESC
F_DESCRIPTION = 19  # CDESCR
F_PROD_TYPE = 45    # PROD_TYPE (V=vehicle)
F_TOWED = 48        # VEHICLES_TOWED_YN

# Satırın geçerli sayılması için en az bu kadar alan olmalı. Eski kayıtlarda
# (2007 öncesi) sondaki alanlar hiç yok; bunlar için TOWED gibi alanları
# okumaya çalışmak IndexError verir.
MIN_FIELDS = F_DESCRIPTION + 1

# CDESCR alanı 2048 karaktere kadar çıkabiliyor; Python'un varsayılan CSV
# alan sınırı bazı sistemlerde bunun altında kalabiliyor.
csv.field_size_limit(1_000_000)


def _yes(value: str) -> bool:
    return value.strip().upper() == "Y"


def _int(value: str) -> int:
    try:
        return int(float(value.strip()))
    except (ValueError, AttributeError):
        return 0


def iter_rows(path: Path) -> Iterator[list[str]]:
    """
    Toplu dosyayı satır satır okur. ZIP ise açmadan içinden akıtır.

    Dosya ~1 GB olabildiği için tamamı belleğe alınmaz. Bozuk satırlar
    (kodlama hatası, kaçış karakteri) atlanır -- 2 milyon satırlık bir veri
    setinde birkaç bozuk kayıt için tüm işi durdurmak mantıksız.
    """
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            names = [n for n in archive.namelist() if n.lower().endswith(".txt")]
            if not names:
                raise SystemExit(f"ZIP içinde .txt bulunamadı: {path}")
            with archive.open(names[0]) as handle:
                # errors="replace": NHTSA dosyasında latin-1 artıkları var.
                text = (line.decode("utf-8", errors="replace") for line in handle)
                yield from csv.reader(text, delimiter="\t", quoting=csv.QUOTE_NONE)
    else:
        with path.open(encoding="utf-8", errors="replace", newline="") as handle:
            yield from csv.reader(handle, delimiter="\t", quoting=csv.QUOTE_NONE)




def build_groups(
    path: Path,
    year_from: int,
    year_to: int,
    brands: set[str] | None,
    min_complaints: int,
) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str, str | None, str], dict[str, Any]] = defaultdict(
        lambda: {
            "complaints": [],
            "years": set(),
            "crash": 0,
            "fire": 0,
            "injuries": 0,
            "deaths": 0,
            "towed": 0,
        }
    )

    seen = kept = 0
    for row in iter_rows(path):
        seen += 1
        if len(row) < MIN_FIELDS:
            continue
        # Yalnızca araç şikayetleri: lastik/çocuk koltuğu/ekipman kayıtları
        # kronik ARAÇ arızası değil. Eski satırlarda alan yoksa araç varsay.
        if len(row) > F_PROD_TYPE and row[F_PROD_TYPE].strip().upper() not in ("V", ""):
            continue

        make = row[F_MAKE].strip().upper()
        otorika_brand = BRAND_MAP.get(make)
        if otorika_brand is None:
            continue  # Türkiye'de satılmayan marka
        if brands and otorika_brand not in brands:
            continue

        year = _int(row[F_YEAR])
        if not (year_from <= year <= year_to):
            continue

        component = row[F_COMPONENT].strip().upper()
        if not component or component in SKIP_COMPONENTS:
            continue

        base_model, engine = split_model_and_engine(otorika_brand, row[F_MODEL])
        if not base_model:
            continue
        otorika_model = normalize_model(otorika_brand, base_model)

        bucket = groups[(otorika_brand, otorika_model, engine, component)]
        summary = row[F_DESCRIPTION].strip()
        if summary:
            bucket["complaints"].append(summary)
        bucket["years"].add(year)
        bucket["crash"] += 1 if _yes(row[F_CRASH]) else 0
        bucket["fire"] += 1 if _yes(row[F_FIRE]) else 0
        bucket["injuries"] += _int(row[F_INJURED])
        bucket["deaths"] += _int(row[F_DEATHS])
        if len(row) > F_TOWED and _yes(row[F_TOWED]):
            bucket["towed"] += 1
        kept += 1

        if seen % 250_000 == 0:
            print(f"  {seen:,} satır okundu, {kept:,} eşleşti...", file=sys.stderr)

    print(f"  toplam {seen:,} satır, {kept:,} eşleşen şikayet", file=sys.stderr)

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
                # Toplu dosyada API'de olmayan iki güçlü ciddiyet sinyali:
                # ölüm sayısı ve aracın çekiciyle götürülme sayısı. "Yolda
                # bıraktı mı" sorusunun en dolaysız ölçüsü çekici kaydıdır.
                "death_count": data["deaths"],
                "towed_count": data["towed"],
                # Sikayet metni tuketicinin KENDI YAZDIGI serbest metindir;
                # NHTSA yapisal alanlari ayirir ama metne yazilan telefon/
                # VIN/adresi filtrelemez. Diske yazmadan once maskeliyoruz --
                # bu dosya LLM moduna girdi olur, yani yurt disina gidebilir.
                "sample_complaints": [
                    redact_free_text(text[:1200])
                    for text in sorted(data["complaints"], key=len, reverse=True)[:12]
                ],
            }
        )

    grouped.sort(key=lambda g: (-g["complaint_count"], g["brand"], g["model"]))
    _report_redactions(grouped)
    return grouped


def _report_redactions(grouped: list[dict]) -> None:
    """
    Kac parca kisisel veri maskelendigini EKRANA YAZAR.

    Maskeleme sessizce calisirsa, desenlerin tutmadigi durum ile metnin
    zaten temiz oldugu durum ayirt edilemez. Ikincisi sorun degil,
    birincisi KVKK acisindan sorun -- ve tam olarak fark edilmesi en zor
    hata turu. Sayilari basmak bunu gorunur kiliyor.

    Not: maskeleme zaten yapilmis metni sayiyoruz, yani rapor "kac maske
    kondu" degil "kac maske VAR" diyor. Amac ayni: sifir cikiyorsa ya veri
    temizdi ya desenler calismadi, ve ikisi de bakilmayi hak eder.
    """
    totals: dict[str, int] = {}
    for group in grouped:
        for text in group.get("sample_complaints") or []:
            for name, count in redaction_report(text).items():
                totals[name] = totals.get(name, 0) + count
    found = {k: v for k, v in totals.items() if v}
    if found:
        summary = ", ".join(f"{k}: {v}" for k, v in sorted(found.items()))
        print(f"  maskelenen kişisel veri -> {summary}", file=sys.stderr)
    else:
        print(
            "  UYARI: şikayet metinlerinde hiç kişisel veri deseni bulunamadı. "
            "Metinler temiz olabilir, ama desenlerin bozulmuş olma ihtimalini "
            "de dışlamayın (seed/redact.py).",
            file=sys.stderr,
        )


def download_bulk() -> Path:
    """Toplu ZIP'i indirir (yaklaşık 100 MB). Zaten varsa yeniden indirmez."""
    import httpx

    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
    target = DOWNLOAD_DIR / "FLAT_CMPL.zip"
    if target.exists():
        print(f"Zaten indirilmiş: {target} (yeniden indirmek için silin)")
        return target

    print(f"İndiriliyor: {BULK_URL}")
    with httpx.stream(
        "GET", BULK_URL, timeout=300.0, follow_redirects=True,
        headers={"User-Agent": "Otorika/0.1 (research)"},
    ) as response:
        response.raise_for_status()
        total = int(response.headers.get("content-length") or 0)
        written = 0
        with target.open("wb") as handle:
            for chunk in response.iter_bytes(1024 * 256):
                handle.write(chunk)
                written += len(chunk)
                if total:
                    print(f"\r  %{written * 100 // total} ({written:,}/{total:,})",
                          end="", file=sys.stderr)
    print(file=sys.stderr)
    return target


def main() -> None:
    parser = argparse.ArgumentParser(
        description="NHTSA toplu şikayet dosyasından arıza grupları çıkarır."
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--download", action="store_true", help="ZIP'i NHTSA'dan indir")
    source.add_argument("--file", help="elde indirilmiş FLAT_CMPL.zip ya da .txt yolu")
    parser.add_argument("--years", default="2012-2024", help="ör. 2018-2022")
    parser.add_argument("--brands", default="", help="virgülle ayrılmış Otorika marka adları")
    parser.add_argument("--min-complaints", type=int, default=3)
    parser.add_argument("--out", default=str(OUTPUT_FILE))
    args = parser.parse_args()

    match = re.fullmatch(r"(\d{4})\s*-\s*(\d{4})", args.years.strip())
    if not match:
        parser.error("--years formatı 'YYYY-YYYY' olmalı (ör. 2018-2022)")
    year_from, year_to = int(match.group(1)), int(match.group(2))

    path = download_bulk() if args.download else Path(args.file)
    if not path.exists():
        parser.error(f"dosya bulunamadı: {path}")

    brands = {b.strip() for b in args.brands.split(",") if b.strip()} or None

    grouped = build_groups(path, year_from, year_to, brands, args.min_complaints)

    out_path = Path(args.out)
    out_path.write_text(json.dumps(grouped, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"\n{len(grouped)} arıza grubu bulundu "
        f"(en az {args.min_complaints} şikayet) -> {out_path}\n"
        f"Sonraki adım: python -m seed.nhtsa_to_seed"
    )


if __name__ == "__main__":
    main()
