# Üçüncü taraf lisansları

Otorika'nın kendi kodu [MIT lisansı](LICENSE) altındadır. Bu dosya projenin
kullandığı veri, yazılım ve varlıkların lisanslarını listeler. Denetim tarihi:
2026-12-25.

## Veri

| Kaynak | Lisans | Şart | Nerede |
|---|---|---|---|
| NHTSA şikâyet veritabanı (ABD Ulaştırma Bakanlığı) | ABD kamu malı | Yok | `seed/chronic_issues_nhtsa.json` (türetilmiş kayıtlar; ham metin yok) |
| Marka → model → motor → yıl ağacı | Otorika (MIT); kendi kayıtlarımızdan türetilir (`seed/build_car_tree_v2.py`) | Yok | `seed/car_tree_v2.json` |
| Elle derlenmiş başlangıç kayıtları | Otorika (MIT); kamuya açık bilgiden kendi ifademizle | Yok | `seed/chronic_issues_seed.json` |
| DVSA MOT anonim muayene verisi (Birleşik Krallık) | [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) | **Atıf zorunlu** | `seed/mot_stats.json` |
| Editoryal kronik arıza kayıtları | Otorika (MIT) | Kaynak metni kopyalanmaz, iki bağımsız kaynak | `seed/manual/` |
| Arıza kodu (DTC) sözlüğü | Otorika (MIT) | SAE J2012 metni kopyalanmadı; kodların anlamı (olgu) kendi Türkçe ifademizle | `app/services/dtc_dictionary.py` |

DVSA atfı: *Contains public sector information licensed under the Open
Government Licence v3.0.* Atıf, MOT'tan gelen her kayıtta `source_note`
alanında saklanır (alan bu yüzden boş bırakılamaz) ve raporda gösterilir.

NHTSA'nın ham şikâyet metinleri (`seed/nhtsa_grouped.json`) depoda
**yoktur**: metinlerde güvenilir biçimde maskelenemeyen kişi adları
bulunduğu için yalnızca yerelde, `seed/nhtsa_ingest.py` ile NHTSA'dan
yeniden üretilir. Depodaki türetilmiş kayıtlar ham metin içermez.

## Yazılım (doğrudan bağımlılıklar)

Tüm bağımlılıklar MIT lisanslı bir projeyle uyumludur. LGPL lisanslı
olanlar değiştirilmeden, ayrı kütüphane olarak kullanılır.

**Backend (Python):** FastAPI, SQLAlchemy, Alembic, pgvector, Pydantic,
pydantic-settings, python-jose, anthropic (MIT); uvicorn, httpx, passlib
(BSD); bcrypt, python-multipart (Apache-2.0); email-validator (Unlicense);
**psycopg (LGPL-3.0)**.

**Web (npm, üretim):** Next.js, React, clsx (MIT); lucide-react (ISC).
Next.js'in isteğe bağlı görsel işleme paketi `sharp`/`libvips`
(Apache-2.0 / LGPL-3.0) ve derleme zamanı verisi `caniuse-lite` (CC-BY-4.0)
dolaylı bağımlılıktır.

**Mobil (Flutter):** flutter_riverpod, dio, cupertino_icons (MIT); go_router,
intl, google_fonts, flutter_secure_storage (BSD-3-Clause); Flutter SDK
(BSD-3-Clause); Material Icons (Apache-2.0).

## Fontlar

| Font | Lisans | Nasıl yükleniyor |
|---|---|---|
| Nunito | SIL Open Font License 1.1 | Web: `next/font` ile derlemede indirilip kendi alanımızdan sunulur. Mobil: `google_fonts` çalışma anında indirir. |
| IBM Plex Mono | SIL Open Font License 1.1 | Web: `next/font` |

## Görsel varlıklar

| Varlık | Lisans |
|---|---|
| Otorika logosu ve monogramı (`docs/brand/`, uygulama ikonları) | Proje sahibine aittir. Kod MIT olsa da **logo ve "Otorika" adı marka olarak kullanılamaz**; çatallar (fork) kendi adlarını ve logolarını kullanmalıdır. |
| Web ana sayfa arka plan shader'ı (`frontend/src/components/ShaderBackground.tsx`) | Otorika için sıfırdan yazıldı (MIT). |
| Ekran görüntüleri (`docs/screenshots/`) | Otorika (MIT) |
| Tanıtım animasyonu (`docs/tanitim.gif`) | Otorika (MIT). Yazılar Archivo fontuyla (SIL OFL 1.1) çizildi; font dosyası depoda yok. **İstisna: araç markası logoları MIT kapsamında değildir.** Animasyondaki logolar (stilize edilmiş çizimler) ve marka adları sahiplerinin tescilli markalarıdır; yalnızca veri tabanının kapsadığı markaları göstermek için kullanılır, iş ortaklığı ya da onay anlamına gelmez. |

## Bilinçli olarak kullanılmayanlar

- **21st.dev topluluk bileşenleri.** Önceki sürümlerde iki bileşen
  ("animated-shader-hero", "button-2") ve bir Shader Builder çıktısı
  kullanılmıştı. Bileşen sayfası lisansı "unknown" gösteriyor ve 21st.dev
  şartları içeriğin izinsiz yeniden dağıtımını yasaklıyor. Bu yüzden
  kaldırıldılar, yerlerine özgün kod yazıldı.
- **PostHog'un RoundHog fontu.** Lisanslıdır. Tasarımın renk ve ölçü
  sistemi posthog.com'dan esinlendi; ad, logo, metin ve font alınmadı.
- Kronik arıza sitelerinden kazınmış veri, TÜV/ADAC raporları, üretici
  teknik servis bültenleri (TSB): telifli ya da lisanslıdır.
