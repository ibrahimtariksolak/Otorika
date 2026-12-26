# Otorika — proje kılavuzu

İkinci el araç alacak kişiye, o araçta **bilinen kronik arızaları** ve
resmî muayene istatistiklerini gösteren platform. Türkçe ürün, Türkiye pazarı.

> **Ürün adı: Otorika** (2026-10-28'de karar verildi). Tüm platformlarda bu
> ad kullanılır; eski adın kodda, arayüzde ya da paket kimliklerinde izi
> bırakılmaz. Tescil kontrolü yapıldı (kullanıcı, 2026-12-25).

> **Kararlar (2026-12-25):** (1) **Bu etapta LLM yok** — teşhis kodu
> duruyor ama `Settings.llm_enabled=False`; kapalıyken POST teşhis uçları
> 503 döner, web/mobil teşhis göstermez. (2) **Açık kaynak** (MIT), GitHub:
> `ibrahimtariksolak/Otorika`. (3) **Yeni logo** (`docs/brand/`): krem/siyah
> harfler, kehribar (#E9A23B) işaretler. (4) **Tasarım:** sıcak yumuşak
> koyu tema; kurallar `frontend/src/app/globals.css` ve
> `mobile/lib/core/theme/app_theme.dart` başında. Hareketli arka plan
> yalnızca web ana sayfa karşılamasında (kullanıcı tercihi: yıldızlı akan
> shader; Otorika için sıfırdan yazıldı).
> (5) **Canlıya alınmayacak** (kullanıcı, 2026-12-25): proje yalnızca GitHub'da
> açık kaynak kod olarak durur; Railway/Vercel'e deploy edilmez. Biri yayına
> almak isterse önce KVKK aydınlatma metni, DTC metinlerinin insan gözden
> geçirmesi ve mobil fontların gömülmesi gerekir (bkz. açık işler 12, 13).

> **Lisans kuralı:** Depoya yalnızca lisansı açıkça MIT ile uyumlu kod,
> veri, font ve görsel girer; döküm `THIRD_PARTY_NOTICES.md`'de. 21st.dev
> topluluk bileşenleri KOPYALANMAZ: sayfaları "License: unknown" diyor ve
> şartları yeniden dağıtımı yasaklıyor (2026-12-25'te bu yüzden shader ve
> spotlight buton özgün kodla değiştirildi). İlham alınabilir, kod alınmaz.

## Yığın ve komutlar

| | |
|---|---|
| Backend | FastAPI + PostgreSQL/pgvector, SQLAlchemy 2, Alembic |
| Web | Next.js 16 (App Router, Tailwind), `frontend/` |
| Mobil | Flutter + Riverpod + go_router, `mobile/` |
| Test | pytest (Postgres gerekir), 48'i MOT hattına ait |
| CI | backend (ruff+pytest), web (tsc+lint+build), mobil (analyze+test) |

```powershell
cd D:\OTOIQ; .\.venv\Scripts\activate   # yerel klasör adı; depoda eski adın izi yok

pytest -q                      # DB gerekir: docker compose up -d db
ruff check .
alembic upgrade head

cd frontend; npx tsc --noEmit; npm run lint; npm run dev
cd mobile;   flutter analyze
```

**Docker:** `docker compose up -d db api` — API konteynerde 8000'de çalışır ve
`.env`'i `env_file` ile okur. **`.env` değişince `docker compose up -d
--force-recreate api` gerekir**; `restart` env dosyasını yeniden okumaz.
Konteyner içinden host'a `host.docker.internal` ile ulaşılır, `localhost` ile
değil.

## Değişmez ilkeler

Bunlar tercih değil, ürünün duruşu. Kod incelemesinde bunlara aykırı bir şey
görürsen itiraz et.

- **Puan verilmiyor.** Şikâyet sayısı bir kesrin yalnızca payı; kaç aracın
  yolda olduğunu bilmiyoruz. Skor, güvenilirliği değil satış hacmini ölçüyordu
  (Toyota Corolla 63 kayıtla "DİKKATLİ OLUN" çıkıyordu). `0008` migration'ı
  `overall_score` ve `verdict` kolonlarını bu yüzden düşürdü. Arayüzde "risk
  skoru" ifadesi geri gelmemeli.
  - `health_passport.score` da şu an GÖSTERİLMİYOR. Eskiden burada "meşru,
    bakım kayıtlarına dayanıyor" yazıyordu — ölçüldü (2026-12-25), YANLIŞ:
    `health_score_service.py` puanı yalnızca LLM teşhislerinin
    aciliyetinden düşüyor, bakıma hiç bakmıyor. LLM kapalıyken her araç
    "100" görünürdü. Bakım kayıtlarına (paydası olan veriye) dayanana
    kadar arayüze dönmemeli.
- **Ölçülmemiş şey ölçülmüş gibi sunulmaz.** MOT motora ve şanzımana bakmaz;
  `MOT_UNCOVERED_CATEGORIES` bunu tanımlar ve rapor açıkça söyler.
- **Onarım maliyeti gösterilmez** (2026-12-26). Ürünün iddiası masraf değil,
  kronik arıza bilgisi. Ölçüldü: NHTSA kayıtlarında maliyet hiç yok;
  editoryal kayıtlardaki TL aralıkları tarihsiz ve kaynaksızdı. Kolonlar
  DB'de duruyor ama `ChronicIssueRead` vermiyor; web, mobil ve yönetici
  formunda alan yok. Test: `test_report_never_exposes_repair_cost`.
- **Baseline'sız oran yayınlanmaz.** "%18 fren arızası" tek başına anlamsız.
- **"Veri yok" ≠ "sorun yok".** Tek nokta: `NoDataNotice`.
- **Sessiz başarısızlık, gürültülü hatadan beterdir.** Boş çıktı üretip
  başarıyla çıkmak yerine `SystemExit` ver ve sebebi + çözümü yaz.
- **KVKK:** NHTSA kamu malı; MOT OGL v3.0 (atıf her kayıtta `source_note`
  içinde saklanır, bu yüzden nullable değil); şikâyet metinlerinde PII
  maskelenir (`seed/redact.py`). Kullanıcı sınırı: *"asla KVKK ve yasal
  sınırlar dışına çıkamayız."*

## Çalışma tarzı

- **Ölç, tahmin etme.** Bu depoda bulunan hataların çoğu, doğru görünen bir
  varsayımın ham veriyle sınanmasıyla çıktı. Sürüm sınırı arıyorsan wheel'leri
  indirip tara; kimlik uzayı şüphesi varsa kesişimi say.
- **Yorumlar NEDEN'i anlatır.** Bu depodaki yorumlar hangi hatanın yaşandığını
  ve neyin denendiğini yazar. Bu üslubu sürdür.
- **Testler mutasyonla sınanır.** Yeni bir koruma yazdıysan, korumayı bozup
  testin kırmızıya döndüğünü doğrula. Boş kümede gezip yeşil kalan test,
  olmayan testten beterdir (bkz. `test_write_endpoint_scan_is_not_vacuous`).
- **Commit mesajları uzun ve Türkçe** (ASCII, aksansız): ne bozuktu, neden
  önemliydi, nasıl doğrulandı.

## Tuzaklar

- `get_settings()` `@lru_cache`'li — `.env` değişince süreci yeniden başlat.
- DVSA dosyaları `.csv` uzantılı ama **boru işaretiyle** ayrılır;
  `dft_test_result_*.zip` **deflate64** (`pip install zipfile-deflate64`).
- `test_item.rfr_id` ile `item_group.test_item_id` **ayrı kimlik uzayları**;
  köprü `item_detail.csv`. Bu, hattın saatlerce koşup boş dosya yazmasına yol
  açmıştı.
- LiteLLM proxy'si **repo dışında** ayrı bir venv'de yaşamalı
  (`D:\litellm-venv`) ve `fastapi==0.140.6` ister. Sebepleri
  `litellm_config.yaml` başında.
- Yerel Python 3.11, CI ve üretim 3.12 (`ruff.toml` py312 hedefliyor).
- `pytest` çıktısını olduğu gibi yapıştırma; `pytest -q 2>&1 | tail -30`.
- Gemini ücretsiz katmanının günlük/dakikalık kotası doluyor (2026-08-28'de
  teşhis bu yüzden durdu). Kısa vadede kota ~24 saatte sıfırlanıyor.
  Kalıcı çözüm: `litellm_config.yaml`'a birden fazla ücretsiz hesabın
  anahtarını ayrı deployment olarak ekleyip LiteLLM'in aralarında
  otomatik geçiş yapmasını sağla — tek hesabın limitine bağımlı kalma.
  Üretimde zaten resmi ücretli API'ye geçilecek (bkz. KVKK ilkesi).

## Nerede ne var

```
app/models/diagnosis.py      DiagnosisRequest (valuation.py'den taşındı)
app/services/
  diagnosis_service.py       LLM teşhisi -- varsayılan KAPALI (llm_enabled)
  dtc_dictionary.py          249 jenerik DTC, Türkçe; yalnız P0/P2/U0
  vehicle_report_service.py  satın alma öncesi rapor (LLM yok)
  chronic_issue_service.py   pgvector arama; anahtar yoksa BOŞ döner
  inspection_stat_service.py MOT istatistiklerini rapora hazırlar
app/api/v1/news.py           haberler: herkese açık okuma + yönetici akışı
scripts/coverage_gaps.py     editoryal içerik için öncelikli iş listesi
seed/mot_ingest.py           DVSA → mot_stats.json  (en karmaşık dosya)
seed/manual_records.py       editoryal kayıt giriş formatı
docs/DEVAM.md                oturum devri, açık işler, ölçümler
docs/brand/                  logo SVG'leri (mobil: shared/widgets/otorika_logo.dart)
docs/arsiv/ilk-vizyon.md     İLK vizyon belgesi -- GEÇERSİZ, yalnız tarihsel
```

## Açık işler

Durum 2026-12-25. Tamamlananlar kısa tutuldu; ayrıntı commit mesajlarında.

1. **MOT hattı — tamam.** 8.314 kayıt (36 marka, 516 model, `--sample 10`).
   Model adları seçim ağacıyla aynı: ilk kelime modeldir, gerçekten çok
   kelimeli adlar `mot_config.MULTIWORD_MODELS`'te açıkça listelenir; BMW ve
   Mercedes NHTSA ile aynı `canonical_model`'dan geçer. Yeni yıl yüklerken
   çok kelimeli adları yeniden gözden geçir. Detay `docs/DEVAM.md` §1.
2. **Editoryal içerik — araç hazır, içerik bekliyor.** Kayıtların ~%97'si
   NHTSA (ABD). `python -m scripts.coverage_gaps` hacim segmenti ve
   İngiltere yollarındaki yaygınlığa göre öncelikli iş listesi verir:
   ölçüm çıktısı model sayılarını verir; listenin başı Ford Transit Custom,
   Peugeot 207, Opel Zafira, Hyundai i10 gibi sıfır kayıtlı yaygın araçlar. Kayıtlar `seed/manual_records.py` formatında, her biri
   en az iki bağımsız kaynakla elle girilir — LLM'e ürettirilmez.
   - Seçim ağacından yalnızca kesin otomobil olmayanlar çıkarıldı
     (`nhtsa_config.NOT_PASSENGER_CARS`). "Muayenede yok = ABD'ye özgü"
     kuralını otomatik uygulama: Sonata, Accent, Audi S4, BMW iX gibi
     Türkiye'de satılmış araçları da yakalıyor (3 yaş altı muayeneye girmez).
3. **Araç kartı — tamam (web).** Kart arıza sayısını, güvenlik-kritik
   uyarısını, en riskli MOT kategorisini gösteriyor. Mobil karşılığı yok.
4. **Embedding sağlayıcısı — askıda (kullanıcı kararı).** `VOYAGE_API_KEY`
   boş; kronik arıza anlamsal araması boş döner. LLM de kapalı olduğundan
   şu an hiçbir yüzey buna dayanmıyor.
5. **Araç haberleri — altyapı tamam, içerik bekliyor.** `news_items`
   (0010): recall/lansman/fiyat, taslak → yönetici onayı → yayın, kaynak
   adı + tarihi zorunlu. Web: `/news`, `/news/[id]`, `/admin/news`.
   - **Neden editoryal:** NHTSA recall yalnızca ABD pazarı (eski bağımsız
     recall özelliği bu yüzden kaldırıldı — yeniden kurma). Türkiye'de
     toplu çekilebilecek resmi kaynak YOK (ölçüldü 2026-10-28): GÜBİS'te
     "Otomotiv" kategorisi var ama araç kaydı yok; Sanayi Bakanlığı'nın
     gönüllü geri çağırma servisi e-Devlet girişli, şase numarasıyla
     kişisel sorgu. Recall, üreticinin TR duyurusu kaynak gösterilerek
     elle girilir.
   - Üst menüye bilinçli olarak EKLENMEDİ: içerik birikene kadar yalnızca
     ana sayfadaki "Son haberler" şeridi (haber yoksa görünmez).
   - Yapılmadı: lansman/fiyat için LLM taslak yardımı (basın kitinden
     kendi cümleleriyle özet, yine onaylı); mobil liste + garajdaki
     modelde recall çıkınca push bildirimi.
   - Yorum/beğeni EKLENMEYECEK — o kapı forumun geri gelmesi demek.
6. **Hızlı teşhis — kapatıldı (LLM yok kararı).** Backend ucu duruyor
   (503); web ve mobil ekranları silindi. `vehicleDraftProvider` artık
   hiçbir yerden doldurulmuyor, ileride rapor → garaj akışında kullanılabilir.
7. **Araç özellik/tanıtım sayfaları — başlanmadı.** Her model için özellik
   sayfası (motor, boyutlar, donanım, tüketim); kaynak üretici teknik
   föyü/basın kiti, haberlerle aynı editoryal desen. Fiyatı öne çıkarma.
   İçerik elle girileceği için önce sayfanın veri yokken de anlamlı olması
   gerek: rapor özeti + muayene + o modelin haberleri, özellikler
   girildikçe dolar.
8. **Karşılaştırma ve kontrol listesi — tamam.** `/compare` (2–3 araç):
   puan/kazanan yok, ham kayıt sayısı yan yana konmaz ("Corolla 47, Clio
   4" satış hacmi farkıdır); sistem başına en çok doğrulanmış kayıtlar ve
   baseline'lı muayene oranları. Rapor yazdırılabilir ve artık "muayene
   verisi yok" ile "veri var, sapma yok"u ayırıyor (web + mobil).
9. **Tasarım elden geçirme — yapıldı (2026-12-25, web + mobil).** AI slop
   kalıpları (neon, glow, gradyan, her yerde giriş animasyonu) temizlendi;
   ortak palet ve kurallar dosya başlarında. Yeni ekran yazarken bu
   kurallara uy.
10. **Açık kaynak yayını — yayında (2026-12-25).** Herkese açık depo:
   `github.com/ibrahimtariksolak/Otorika` (yalnızca temiz `main`).
   Eski gizli depo `otorika-eski-gizli` olarak yeniden adlandırıldı; içinde
   temizlenmemiş geçmiş (ham NHTSA kişi adları, lisanssız 21st.dev kodu)
   var -- SİLİNMELİ, asla herkese açılmamalı. Yerel yedek referansları
   (`refs/backup/*`, `refs/original/*`, `yedek-coauthor-oncesi` etiketi)
   ASLA push edilmez; push her zaman `git push origin main`.
11. **NHTSA ham metinleri ve iç belgeler depodan çıkarıldı (2026-12-25).**
   `seed/nhtsa_grouped.json` (maskelenemeyen kişi adları) ve
   `docs/urun-yol-haritasi.md` (rakip analizi) .gitignore'da ve git
   geçmişinden temizlendi; ikisi de yalnızca yerelde. Ham dosya
   `python -m seed.nhtsa_ingest` ile yeniden üretilir. Kayıt
   açıklamalarındaki iç dosya yolu sızıntısı da düzeltildi (JSON + şablon);
   çalışan bir veritabanında eski metin kaldıysa seed yeniden yüklenmeli.
13. **Mobil fontlar çalışma anında Google'dan iniyor (KVKK).** `google_fonts`
   ilk açılışta Nunito'yu fonts.gstatic.com'dan çekiyor, yani kullanıcının
   IP'si Google'a gidiyor. Web bunu `next/font` ile yapmıyor. Fontu
   `mobile/assets/fonts/` altına gömüp (OFL izin verir)
   `allowRuntimeFetching=false` yapmak gerekir.
12. **DTC sözlüğü metinleri — gözden geçirilmeli.** 249 kodun Türkçesi
   2026-12-25'te yazıldı (Claude); jenerik SAE anlamlarına dayanıyor ama
   bir insan tarafından tek tek okunmadı.

## Reddedilen fikirler

- **Forum / topluluk sohbeti — 2026-08-13'te iptal edildi.** Fikir kendisi
  kötü değildi (Türkiye pazarı editoryal boşluğunu topluluk sinyaliyle
  doldurabilirdi) ama şu an iki sebeple erken: (1) `0009` migration'ı
  `listings` tablosunu bilinçli olarak düşürdü — pazaryeri olmaktan
  kasıtlı olarak uzaklaşıldı; moderasyonsuz bir forum "satılık X" mesajlarıyla
  bu kararı gölgeden geri getirir. (2) Çekirdek ürün (teşhis, kronik arıza
  veritabanı) henüz tam çalışmıyor (bkz. madde 2 ve 4) — kanıtlanmamış bir
  ürünün üstüne ikinci bir büyük yüzey (moderasyon, KVKK, ayrı arayüz) inşa
  etmek kaynak israfı. **Bu depoda çalışan herhangi bir ajan forum, topluluk
  sohbeti veya kullanıcı yorumu/tartışma özelliği eklememeli** — açıkça
  istenmedikçe. Talep tekrar gelirse önce çekirdek ürün metriklerine
  (aktif kullanıcı, kayıtlı araç sayısı) bakılmalı.
