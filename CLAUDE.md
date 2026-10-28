# Otorika — proje kılavuzu

İkinci el araç alacak kişiye, o araçta **bilinen kronik arızaları** ve
resmî muayene istatistiklerini gösteren platform. Türkçe ürün, Türkiye pazarı.

> **Ürün adı: Otorika** (2026-10-28'de karar verildi). Tüm platformlarda bu
> ad kullanılır; eski adın kodda, arayüzde ya da paket kimliklerinde izi
> bırakılmaz. Tescil için TÜRKPATENT'te otomotiv sınıfında Otokar
> yakınlığı ve alan adı kontrolü hâlâ yapılmalı.

## Yığın ve komutlar

| | |
|---|---|
| Backend | FastAPI + PostgreSQL/pgvector, SQLAlchemy 2, Alembic |
| Web | Next.js 16 (App Router, Tailwind), `frontend/` |
| Mobil | Flutter + Riverpod + go_router, `mobile/` |
| Test | pytest (Postgres gerekir), 48'i MOT hattına ait |

```powershell
cd D:\OTORIKA; .\.venv\Scripts\activate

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
  - İstisna: `health_passport.score` meşru — kullanıcının **kendi** bakım
    kayıtlarına dayanıyor, yani paydası var.
- **Ölçülmemiş şey ölçülmüş gibi sunulmaz.** MOT motora ve şanzımana bakmaz;
  `MOT_UNCOVERED_CATEGORIES` bunu tanımlar ve rapor açıkça söyler.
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
  diagnosis_service.py       RAG + tool-calling teşhis
  chronic_issue_service.py   pgvector arama; anahtar yoksa BOŞ döner
  inspection_stat_service.py MOT istatistiklerini rapora hazırlar
app/api/v1/news.py           haberler: herkese açık okuma + yönetici akışı
scripts/coverage_gaps.py     editoryal içerik için öncelikli iş listesi
seed/mot_ingest.py           DVSA → mot_stats.json  (en karmaşık dosya)
seed/manual_records.py       editoryal kayıt giriş formatı
docs/DEVAM.md                oturum devri, açık işler, ölçümler
```

## Açık işler

Durum 2026-10-28. Tamamlananlar kısa tutuldu; ayrıntı commit mesajlarında.

1. **MOT hattı — tamam.** 9.006 kayıt (36 marka, 750 model). Detay
   `docs/DEVAM.md` §1.
   - **Açık hata (ölçüldü):** muayene verisinde model adları donanım eki
     taşıyor — "Fiesta St-Line", "Corsa Elite", "208 Allure", "Clio
     Iconic", "Golf R-Line" (34 model, 9.006 satırın 96'sı). Rapor model
     adını birebir eşleştirdiği için "Fiesta" soran bu veriyi görmüyor.
     Düzeltme `seed/mot_config.normalize_model`'da, ama KÖR bir ek
     temizliği yapma: "Prius Plus" gerçek bir model adı. Sonra hattı
     yeniden koştur ve `load_mot --replace-year 2023`.
2. **Editoryal içerik — araç hazır, içerik bekliyor.** Kayıtların ~%97'si
   NHTSA (ABD). `python -m scripts.coverage_gaps` hacim segmenti ve
   İngiltere yollarındaki yaygınlığa göre öncelikli iş listesi verir:
   1.010 modelin 549'unda yalnızca muayene verisi var, sıfır kayıt
   (listenin başı: Peugeot 207/206, Opel Zafira/Vectra, Hyundai i10/i30,
   Toyota Auris). Kayıtlar `seed/manual_records.py` formatında, her biri
   en az iki bağımsız kaynakla elle girilir — LLM'e ürettirilmez.
   - **Yan bulgu:** seçim ağacında 222 model muhtemelen ABD'ye özgü
     (F-150, E-450, Econoline): ağaç NHTSA kayıtlarından türediği için
     marka seçicide de görünüyorlar. Ağaçtan ayıklanmalı.
3. **Araç kartı — tamam (web).** Kart arıza sayısını, güvenlik-kritik
   uyarısını, en riskli MOT kategorisini gösteriyor. Mobil karşılığı yok.
4. **Embedding sağlayıcısı — askıda (kullanıcı kararı).** `VOYAGE_API_KEY`
   boş; teşhis kronik arıza veritabanına dayanmıyor
   (`based_on_known_chronic_issue` dürüstçe `false`).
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
6. **Hızlı teşhis — tamam (web + mobil).** `POST /diagnosis/quick`, hiçbir
   şey kaydetmez; IP başına + toplam saatlik sınır. Sonuçta "garajına
   ekle" daveti aracı kayıt akışı boyunca taşır (web `?next=`, mobil
   `vehicleDraftProvider`).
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
9. **Tasarım elden geçirme — ikinci deneme.** İlk deneme istenen
   profesyonellikte olmadı. Madde 6 ve 8 bitti; 7 başlamadan önce mi
   sonra mı yapılacağına karar ver (yarı bitmiş sayfaları iki kez
   giydirme), sonra tutarlı bir tipografi/boşluk sistemiyle tek geçişte.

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
