"""
Aşama 2 -- Gruplanmış NHTSA şikayetlerini kronik arıza kaydına çevirir.

Girdi : seed/nhtsa_grouped.json  (nhtsa_ingest.py çıktısı, İngilizce ham metin)
Çıktı : seed/chronic_issues_nhtsa.json  (load_seed.py'nin okuduğu formatta)

İki mod vardır:

  --mode template (VARSAYILAN, ÜCRETSİZ)
      Hiçbir API çağrısı yapmaz, hiçbir kredi/ücret harcamaz. Başlık ve olası
      neden, seed/nhtsa_config.py'deki bileşen sözlüğünden şablonla üretilir;
      belirti (symptom) şikayet sayısı ve güvenlik bayraklarından (kaza/yangın/
      yaralanma) deterministik olarak yazılır. Maliyet tahmini alanları boş
      bırakılır (uydurma sayı vermemek için) -- bunları elle doldurmak isteyen
      chronic_issues_seed.json'a elle ekleyebilir.

  --mode llm (OPSİYONEL, ÜCRETLİ)
      Claude'a tool-calling ile her grup için ayrı bir istek atar; daha akıcı
      Türkçe metin ve gerçek maliyet tahmini üretir ama Anthropic API kredisi
      harcar. ANTHROPIC_API_KEY gerektirir. Yalnızca bunu bilerek istediğinizde
      kullanın: `python -m seed.nhtsa_to_seed --mode llm --limit 25` gibi
      küçük bir grupla önce maliyeti/kaliteyi görün.

Her iki modda da:
  * confidence şikayet sayısından deterministik hesaplanır, LLM'e bırakılmaz.
  * verification_count = gerçek şikayet sayısı.
  * source_note kaydın NHTSA kökenli olduğunu ve kaç şikayete dayandığını yazar.
  * Her kayıt üretildiği anda diske yazılır; script durdurulup yeniden
    çalıştırıldığında üretilmiş grupları atlar (resume) -- llm modunda bu
    aynı zamanda tekrar tekrar kredi harcanmasını da engeller.

Kullanım:
    python -m seed.nhtsa_to_seed                     # ücretsiz, tüm gruplar
    python -m seed.nhtsa_to_seed --min-complaints 5   # yalnızca daha güvenilir gruplar
    python -m seed.nhtsa_to_seed --mode llm --limit 25
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

from seed.nhtsa_config import (
    canonical_model,
    cause_for_component,
    translate_component,
)
from seed.redact import redact_free_text

INPUT_FILE = Path(__file__).parent / "nhtsa_grouped.json"
OUTPUT_FILE = Path(__file__).parent / "chronic_issues_nhtsa.json"

ISSUE_TOOL = {
    "name": "submit_chronic_issue",
    "description": "Verilen şikayet yığınını tek bir Türkçe kronik arıza kaydına dönüştürür.",
    "input_schema": {
        "type": "object",
        "properties": {
            "is_coherent_issue": {
                "type": "boolean",
                "description": (
                    "Şikayetler tek ve tutarlı bir kronik arızaya mı işaret ediyor? "
                    "Birbiriyle alakasız, tekil kullanıcı hataları ya da sürüş "
                    "tercihine dair yakınmalar ise false."
                ),
            },
            "title": {
                "type": "string",
                "description": "Kısa Türkçe arıza başlığı, en fazla 90 karakter. Ör. 'Şanzıman kontrol ünitesi yazılım sorunları'.",
            },
            "symptom": {
                "type": "string",
                "description": "Sürücünün fark ettiği belirtiler, 1-3 cümle, Türkçe.",
            },
            "probable_cause": {
                "type": "string",
                "description": "Teknik olası neden, 1-3 cümle, Türkçe. Sadece şikayetlerden çıkarılabilenler.",
            },
            "estimated_cost_min_try": {
                "type": "number",
                "description": "Türkiye'de yetkili olmayan bir serviste onarımın alt sınırı (TL).",
            },
            "estimated_cost_max_try": {
                "type": "number",
                "description": "Yetkili serviste onarımın üst sınırı (TL).",
            },
        },
        "required": [
            "is_coherent_issue",
            "title",
            "symptom",
            "probable_cause",
            "estimated_cost_min_try",
            "estimated_cost_max_try",
        ],
    },
}

SYSTEM_PROMPT = """Sen bir otomotiv teknik editörüsün. Sana ABD NHTSA veritabanından
alınmış, aynı araç ve aynı bileşen için girilmiş İngilizce kullanıcı şikayetleri
verilecek. Görevin bunları tek bir Türkçe kronik arıza kaydına indirgemek.

Kesin kurallar:
- SADECE sana verilen şikayetlerde geçen bilgilere dayan. Şikayetlerde olmayan
  bir parça adı, arıza kodu ya da teknik ayrıntı UYDURMA.
- Şikayetler birbiriyle alakasızsa, tekil kullanıcı hatasıysa ya da bir arıza
  değil kişisel tercih/şikayetse is_coherent_issue=false döndür ve diğer
  alanları kısa tut.
- Çıktının tamamı Türkçe olmalı; İngilizce teknik terimleri Türkçe karşılığıyla
  ver (parantez içinde orijinali bırakabilirsin).
- Maliyet tahminini Türkiye piyasa koşullarına ve 2026 fiyat seviyesine göre TL
  cinsinden ver. Emin değilsen geniş bir aralık ver.
- Abartma. "Tüm araçlarda görülür" gibi genellemeler yapma; şikayet sayısı
  sınırlıdır ve bu ABD pazarı verisidir.
- Yalnızca submit_chronic_issue aracını kullanarak yanıt ver."""


def _confidence_for(count: int) -> str:
    """Güven seviyesi LLM'e bırakılmaz; şikayet sayısından deterministik türetilir."""
    if count >= 15:
        return "high"
    if count >= 6:
        return "medium"
    return "low"


def _canonicalize_models(groups: list[dict]) -> list[dict]:
    """
    Donanim kodlarini model adina cevirir ve gruplari YENIDEN BIRLESTIRIR.

    NHTSA'nin model alani Alman markalarinda modeli degil donanim kodunu
    tasiyor; sonucta tek bir araba secim agacinda onlarca parcaya
    boluüyordu (BMW 3 Serisi -> 14 giris, Mercedes C -> 11 giris).

    Yalnizca adi degistirmek YETMEZ: "320I / Motor" ile "328D / Motor"
    artik ayni (model, bilesen) ciftine dustugu icin sikayet sayilari
    TOPLANMALI. Toplamasaydik ayni araca ait iki ayri kayit uretilir ve
    kullanici tekrar eden kartlar gorurdu.

    Motosiklet kayitlari (canonical_model None dondurur) tamamen atilir.
    """
    merged: dict[tuple, dict] = {}
    dropped = 0

    for group in groups:
        model = canonical_model(group["brand"], group["model"])
        if model is None:
            dropped += 1
            continue

        group = {**group, "model": model}
        key = (
            group["brand"],
            model,
            group.get("engine_code") or "-",
            group["component"],
        )
        existing = merged.get(key)
        if existing is None:
            merged[key] = group
            continue

        # Ayni araca ait iki grup birlesiyor: sayilar toplanir, yil araligi
        # BIRLESIM olur, ornek sikayetler bir araya gelir.
        existing["complaint_count"] += group["complaint_count"]
        for field in ("crash_count", "fire_count", "injury_count",
                      "death_count", "towed_count"):
            if field in existing and field in group:
                existing[field] += group[field]
        if group.get("year_from"):
            existing["year_from"] = min(
                existing.get("year_from") or group["year_from"], group["year_from"]
            )
        if group.get("year_to"):
            existing["year_to"] = max(
                existing.get("year_to") or group["year_to"], group["year_to"]
            )
        samples = existing.get("sample_complaints") or []
        samples.extend(group.get("sample_complaints") or [])
        existing["sample_complaints"] = samples[:5]

    if dropped:
        print(f"  {dropped} grup atıldı (otomobil değil)", file=sys.stderr)
    if len(merged) != len(groups) - dropped:
        print(
            f"  model adları normalleştirildi: "
            f"{len(groups) - dropped} grup -> {len(merged)} grup",
            file=sys.stderr,
        )
    return list(merged.values())


def _group_key(group: dict) -> str:
    return "|".join(
        [
            group["brand"],
            group["model"],
            group.get("engine_code") or "-",
            group["component"],
        ]
    )


def _source_note(group: dict) -> str:
    return (
        f"NHTSA (ABD) şikayet veritabanı: {group['complaint_count']} şikayet, "
        f"bileşen '{group['component']}'. ABD pazarı verisidir; "
        f"Türkiye'deki donanım ve kullanım koşullarıyla birebir örtüşmeyebilir."
    )


def _base_record(group: dict) -> dict[str, Any]:
    return {
        "_source_key": _group_key(group),
        "brand": group["brand"],
        "model": group["model"],
        "engine_code": group.get("engine_code"),
        "year_from": group["year_from"],
        "year_to": group["year_to"],
        "source_type": "nhtsa",
        "source_note": _source_note(group),
        "confidence": _confidence_for(group["complaint_count"]),
        "verification_count": group["complaint_count"],
    }


# ---------------------------------------------------------------------------
# Şablon modu -- API çağrısı yok, ücretsiz.
# ---------------------------------------------------------------------------


def build_template_record(group: dict) -> dict[str, Any]:
    """
    Hiçbir dış servise istek atmadan, tamamen yerel/deterministik olarak bir
    kronik arıza kaydı üretir. Kalite LLM moduna göre daha sadedir (genel
    bileşen açıklaması + sayısal özet) ama %100 ücretsizdir ve halüsinasyon
    riski sıfırdır -- her cümle doğrudan sayısal veriden türetilir.
    """
    component_tr = translate_component(group["component"])
    count = group["complaint_count"]

    # Motor/donanım kodu BAŞLIĞA girer. İki sebeple:
    #
    # 1. Aynı modelin farklı motorları farklı arızalar yaşar; kullanıcı iki
    #    satırı ayırt edebilmeli. Başlıksız hâlde arayüzde birbirinin aynı
    #    görünen satırlar çıkıyordu.
    # 2. Tekilleştirme anahtarı (marka, model, başlık) üzerinden çalışıyor.
    #    Motor kodu başlıkta yokken "Corolla 1.8 / Motor" ile "Corolla LE /
    #    Motor" aynı anahtarı üretiyor ve ikincisi SESSİZCE düşüyordu --
    #    9.252 gruptan ~1.700'ü bu yüzden veritabanına hiç girmedi.
    engine = (group.get("engine_code") or "").strip()
    title = f"{component_tr} ile ilgili tekrarlayan arıza bildirimi"
    if engine:
        title += f" ({engine})"

    year_range = f"{group['year_from']}-{group['year_to']}"
    symptom = (
        f"{group['brand']} {group['model']} ({year_range} model yılları) için "
        f"NHTSA'ya {component_tr.lower()} kategorisinde {count} kullanıcı şikayeti "
        f"girilmiştir. Şikayetlerin ayrıntılı metinleri NHTSA'nın herkese açık "
        f"şikâyet veritabanında (nhtsa.gov) incelenebilir."
        # Eskiden "seed/nhtsa_grouped.json dosyasında incelenebilir" diyordu:
        # kullanıcıya bir iç dosya yolu gösteriyordu ve o dosya artık depoda
        # bile değil (ham metinlerde maskelenemeyen kişi adları var, bkz.
        # .gitignore).
    )
    flags = []
    if group.get("crash_count"):
        flags.append(f"{group['crash_count']} kaza")
    if group.get("fire_count"):
        flags.append(f"{group['fire_count']} yangın")
    if group.get("injury_count"):
        flags.append(f"{group['injury_count']} yaralanma")
    if flags:
        symptom += " Bildirimler arasında " + ", ".join(flags) + " vakası da bulunuyor."

    probable_cause = cause_for_component(group["component"]) + (
        " (Bu, bileşen kategorisine dair genel bir açıklamadır; bu araca özgü "
        "kesin arıza nedeni değildir.)"
    )

    record = _base_record(group)
    record.update(
        {
            "title": title[:255],
            "symptom": symptom,
            "probable_cause": probable_cause,
            # Şablon modunda maliyet UYDURULMAZ -- bilinmiyorsa boş bırakılır.
            "estimated_cost_min_try": None,
            "estimated_cost_max_try": None,
        }
    )
    return record


def convert_template(groups: list[dict], limit: int | None, rebuild: bool = False) -> None:
    # Varsayılan olarak artımlı çalışır: daha önce çevrilmiş gruplar atlanır.
    # Bu, LLM modunda yarıda kesilen işi sürdürmek için gerekli.
    #
    # AMA şablon metni ya da başlık biçimi değiştiğinde artımlı mod yanıltıcı
    # olur: "0 yeni kayıt" der ve eski metinleri olduğu gibi bırakır. O
    # durumda --rebuild ile baştan üretmek gerekir.
    if rebuild:
        records: list[dict] = []
        done_keys: set[str] = set()
    else:
        records, done_keys = _load_existing()
    pending = [g for g in groups if _group_key(g) not in done_keys]
    if limit is not None:
        pending = pending[:limit]

    for group in pending:
        records.append(build_template_record(group))

    OUTPUT_FILE.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    usable = [r for r in records if not r.get("_skipped")]
    print(
        f"[template] {len(pending)} yeni kayıt üretildi (API çağrısı yapılmadı, "
        f"ücret harcanmadı). Toplam {len(usable)} kullanılabilir kayıt -> {OUTPUT_FILE}"
    )


# ---------------------------------------------------------------------------
# LLM modu -- opsiyonel, Anthropic API kredisi harcar.
# ---------------------------------------------------------------------------


def _build_user_message(group: dict) -> str:
    engine = group.get("engine_code") or "motor/donanım belirtilmemiş"
    header = (
        f"Araç: {group['brand']} {group['model']} ({engine}), "
        f"model yılları {group['year_from']}-{group['year_to']}.\n"
        f"Bileşen: {group['component']} ({translate_component(group['component'])}).\n"
        f"Toplam şikayet sayısı: {group['complaint_count']}"
    )
    flags = []
    if group.get("crash_count"):
        flags.append(f"{group['crash_count']} kaza bildirimi")
    if group.get("fire_count"):
        flags.append(f"{group['fire_count']} yangın bildirimi")
    if group.get("injury_count"):
        flags.append(f"{group['injury_count']} yaralanma bildirimi")
    if flags:
        header += "\nGüvenlik işaretleri: " + ", ".join(flags)

    # İkinci savunma hattı: metin ingest sırasında zaten maskelendi, ama
    # elle düzenlenmiş ya da eski bir nhtsa_grouped.json yüklenmiş olabilir.
    # Yurt dışına veri gönderen tek nokta burası; maskelemeyi burada da
    # uygulamak ucuz, atlamak pahalı.
    body = "\n\n".join(
        f"--- Şikayet {i + 1} ---\n{redact_free_text(text)}"
        for i, text in enumerate(group.get("sample_complaints", []))
    )
    return f"{header}\n\nŞikayetler:\n\n{body}"


def convert_llm(groups: list[dict], limit: int | None) -> None:
    import anthropic

    from app.core.config import get_settings

    settings = get_settings()
    if not settings.anthropic_api_key:
        print(
            "HATA: ANTHROPIC_API_KEY tanımlı değil. .env dosyanıza ekleyin "
            "(ya da --mode template kullanın -- ücretsizdir).",
            file=sys.stderr,
        )
        raise SystemExit(1)

    records, done_keys = _load_existing()
    if done_keys:
        print(f"{len(done_keys)} kayıt zaten üretilmiş, atlanıyor.")

    client_kwargs: dict[str, Any] = {"api_key": settings.anthropic_api_key, "timeout": 90.0}
    if settings.anthropic_base_url:
        client_kwargs["base_url"] = settings.anthropic_base_url
    client = anthropic.Anthropic(**client_kwargs)

    pending = [g for g in groups if _group_key(g) not in done_keys]
    if limit is not None:
        pending = pending[:limit]

    skipped_incoherent = 0
    for index, group in enumerate(pending, start=1):
        key = _group_key(group)
        label = f"{group['brand']} {group['model']} / {group['component']}"
        print(f"[{index}/{len(pending)}] {label} ({group['complaint_count']} şikayet)")

        try:
            response = client.messages.create(
                model=settings.anthropic_model,
                max_tokens=1500,
                system=SYSTEM_PROMPT,
                tools=[ISSUE_TOOL],
                tool_choice={"type": "tool", "name": "submit_chronic_issue"},
                messages=[{"role": "user", "content": _build_user_message(group)}],
            )
        except anthropic.APIStatusError as exc:
            if exc.status_code == 429:
                print("    ! rate limit, 30 sn bekleniyor")
                time.sleep(30)
                continue
            print(f"    ! API hatası {exc.status_code}, atlanıyor", file=sys.stderr)
            continue
        except (anthropic.APIConnectionError, anthropic.APITimeoutError) as exc:
            print(f"    ! bağlantı hatası ({exc}), atlanıyor", file=sys.stderr)
            continue

        block = next((b for b in response.content if b.type == "tool_use"), None)
        if block is None:
            print("    ! yapılandırılmış çıktı gelmedi, atlanıyor", file=sys.stderr)
            continue

        result = block.input
        if not result.get("is_coherent_issue"):
            skipped_incoherent += 1
            print("    - tutarlı bir kronik arıza değil, elendi")
            records.append({"_source_key": key, "_skipped": True})
            OUTPUT_FILE.write_text(
                json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            continue

        record = _base_record(group)
        record.update(
            {
                "title": result["title"][:255],
                "symptom": result["symptom"],
                "probable_cause": result["probable_cause"],
                "estimated_cost_min_try": result.get("estimated_cost_min_try"),
                "estimated_cost_max_try": result.get("estimated_cost_max_try"),
            }
        )
        records.append(record)

        # Her kayıttan sonra yaz -- script yarıda kesilirse ilerleme kaybolmasın
        # (ve zaten harcanan kredi boşa gitmesin).
        OUTPUT_FILE.write_text(
            json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    usable = [r for r in records if not r.get("_skipped")]
    print(
        f"\n[llm] Bitti. Toplam {len(usable)} kullanılabilir kayıt "
        f"({skipped_incoherent} grup bu turda elendi) -> {OUTPUT_FILE}"
    )


def _load_existing() -> tuple[list[dict], set[str]]:
    if not OUTPUT_FILE.exists():
        return [], set()
    try:
        records = json.loads(OUTPUT_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return [], set()
    return records, {r["_source_key"] for r in records if "_source_key" in r}


def _confirm_cross_border_transfer(assume_yes: bool) -> None:
    """
    LLM modu, şikayet metinlerini yurt dışındaki bir servise gönderir.

    Metin ingest sırasında maskelenir (e-posta, telefon, VIN, adres, plaka)
    ama serbest metne gömülü KİŞİ ADLARI desenle güvenilir şekilde
    kaldırılamaz. Bu yüzden aktarım sessizce olmamalı: kullanıcı ne
    gönderdiğini bilerek onaylamalı.

    Varsayılan mod (template) bu metni hiç kullanmaz -- en güvenli yol
    zaten varsayılandır.
    """
    print(
        "\n⚠  YURT DIŞI VERİ AKTARIMI\n"
        "   --mode llm, NHTSA şikayet metinlerini Anthropic'e (yurt dışı) gönderir.\n"
        "   Metinlerdeki e-posta, telefon, VIN, adres ve plaka maskelenmiştir\n"
        "   (bkz. seed/redact.py), ANCAK serbest metne gömülü kişi adları\n"
        "   desenle güvenilir şekilde kaldırılamaz.\n"
        "   Ücretsiz ve aktarımsız alternatif: --mode template (varsayılan).\n",
        file=sys.stderr,
    )
    if assume_yes:
        print("   --yes verildi, devam ediliyor.\n", file=sys.stderr)
        return
    answer = input("   Devam etmek için 'evet' yazın: ").strip().lower()
    if answer != "evet":
        print("İptal edildi.", file=sys.stderr)
        raise SystemExit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="NHTSA gruplarını kronik arıza kaydına çevirir.")
    parser.add_argument("--input", default=str(INPUT_FILE))
    parser.add_argument("--limit", type=int, default=None, help="yalnızca ilk N grubu işle")
    parser.add_argument(
        "--min-complaints",
        type=int,
        default=0,
        help="bu sayının altında şikayeti olan grupları hiç işleme",
    )
    parser.add_argument(
        "--mode",
        choices=["template", "llm"],
        default="template",
        help=(
            "template (varsayılan): ücretsiz, API çağrısı yok. "
            "llm: Claude ile daha akıcı metin/maliyet tahmini, kredi harcar."
        ),
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="--mode llm için yurt dışı aktarım onayını sormadan geç (CI için)",
    )
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help=(
            "mevcut çıktıyı yok sayıp tüm kayıtları baştan üret. "
            "Şablon metni ya da başlık biçimi değiştiğinde gerekir — "
            "artımlı mod aksi hâlde '0 yeni kayıt' deyip eskiyi bırakır."
        ),
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(
            f"HATA: {input_path} yok. Önce `python -m seed.nhtsa_ingest` çalıştırın.",
            file=sys.stderr,
        )
        raise SystemExit(1)

    groups = json.loads(input_path.read_text(encoding="utf-8"))
    if args.min_complaints:
        groups = [g for g in groups if g["complaint_count"] >= args.min_complaints]

    groups = _canonicalize_models(groups)

    if args.mode == "llm":
        _confirm_cross_border_transfer(args.yes)
        convert_llm(groups, args.limit)
    else:
        convert_template(groups, args.limit, rebuild=args.rebuild)


if __name__ == "__main__":
    main()
