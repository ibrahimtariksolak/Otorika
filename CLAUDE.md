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
seed/mot_ingest.py           DVSA → mot_stats.json  (en karmaşık dosya)
seed/manual_records.py       editoryal kayıt giriş formatı
docs/DEVAM.md                oturum devri, açık işler, ölçümler
```

## Açık işler

1. **MOT hattı tamamlandı ve doğrulandı** — `rfr_id` köprüsü düzeltildi
   (`a8c3e4d`), `seed/mot_stats.json` üretildi (5,88 MB, 171.115 satır),
   `seed.load_mot --replace-year 2023` çalıştırıldı: 9.006 yeni kayıt,
   `inspection_stats` tablosunda doğrulandı (36 marka, 750 model). Detay
   `docs/DEVAM.md` §1'de.
2. **Editoryal içerik** — kayıtların ~%97'si NHTSA, yani ABD pazarı. Clio,
   Egea, Octavia, Mégane gibi Türkiye'nin en çok sürdüğü araçlarda neredeyse
   hiç kayıt yok. Kalıcı çözüm bu.
3. **Tasarım elden geçirme** — ekranlar ürünün ne bildiğini göstermiyor;
   araç kartı isim/yıl/km yazıyor, arıza sayısını değil.
4. **Embedding sağlayıcısı** — `VOYAGE_API_KEY` boş olduğu için teşhis şu an
   kronik arıza veritabanına hiç dayanmıyor (`based_on_known_chronic_issue`
   dürüstçe `false` dönüyor).
5. **Araç haberleri bölümü** — onaylı kapsam, planı aşağıda. Kullanıcı
   üretimi içerik YOK; forum ile karıştırılmamalı (bkz. "Reddedilen"
   bölümü).
   - İki içerik türü, iki farklı otomasyon seviyesi:
     - **Geri çağırma (recall) duyuruları**: neredeyse tam otomatik.
       Kaynak kamu verisi (NHTSA recall API zaten kullanılıyor, Türkiye
       tarafında Ticaret Bakanlığı/TSE duyuruları eklenecek) — MOT/NHTSA
       hattıyla aynı güven seviyesi, `source_note` deseniyle atıflandır.
       Bu, ürünün "bilinen arıza" misyonuyla doğrudan örtüşen kısım;
       önce bu yapılmalı.
       > **2026-08-28 not:** Eski bağımsız "geri çağırma" özelliği
       > kaldırıldı — hem veri kapsamı boştu hem arayüz kullanışsızdı.
       > Kök neden aynı %97-NHTSA sorunu: NHTSA recall API sadece ABD'de
       > satılan araçları kapsıyor, Türkiye pazarındaki Clio/Egea/Octavia
       > gibi modeller için sonuç gelmiyordu. **Recall'ı ayrı bir özellik
       > olarak yeniden kurma** — bu haberler boru hattının bir parçası
       > olarak, Türkiye kaynaklı veriyle ve yeni bir liste/kart UI'ıyla
       > geri gelmeli.
     - **Lansman/fiyat haberleri**: yarı otomatik. Üreticinin resmi basın
       kitinden (press kit) rakam/donanım/görsel al — bunlar editoryal
       kullanım için zaten izinli, telif sorunu yok. LLM bu yapılandırılmış
       veriden kendi cümleleriyle Türkçe özet yazar (üreticinin pazarlama
       metnini birebir kopyalamaz), yayın öncesi bir kişi onaylar. Basın
       kiti yoksa AI ile üretilmiş jenerik/temsili görsel kullanılır
       (markaya özgü tasarım detaylarını taklit etmeyen), YouTube gibi
       telifli kaynaklardan görüntü alıp "AI ile yeniden üretmek" KULLANMA
       — bu türev eser sayılır, kaynağı değiştirmiş olmaz.
   - Her haber girdisinde kaynak + tarih zorunlu (MOT/NHTSA'daki
     `source_note` deseniyle aynı: nullable değil, fiyat/kampanya gibi
     zamana bağlı rakamlar güncelliğini kaybedebilir).
   - Sıralama: önce backend + web'de MVP olarak yayınla, içerik boru hattı
     (kaynak seçimi, LLM taslak kalitesi, editoryal onay ritmi) gerçek
     yayınla kanıtlanmadan mobile taşıma. Boru hattı oturunca mobile aynı
     API'yi tüketen bir liste+detay ekranı olarak ekle (`chronic_issues`
     modülüyle aynı desen, girişsiz/public rota). Mobildeki asıl katma
     değer recall bildirimidir: kullanıcının kendi garajındaki (`/vehicles`)
     bir modelle ilgili geri çağırma çıkınca push bildirimi — web'in
     yapamayacağı, elde tutmayı doğrudan artıran bir özellik.
   - Sadece okunur içerik akışı. Yorum/beğeni gibi etkileşim EKLENMEYECEK
     — o kapı forum'un geri gelmesi demektir.
6. **Teşhis öncesi araç kaydı zorunluluğu — sürtünme noktası.** Şu an AI
   teşhisi yalnızca `/vehicles/:id` altında, yani önce garaja araç
   kaydetmek gerekiyor. Oysa `/vehicle-report` zaten girişsiz/public bir
   emsal (bkz. `app_router.dart`). Aynı deseni teşhise de uygula: yeni bir
   `/diagnosis/quick` rotası, marka/model/yıl/semptom gir → kaydetmeden
   sonuç gör → sonuçta "garajına eklemek ister misin" daveti. Hesap
   şartını sonuca ertelemek, ilk denemeyi kolaylaştırır.
7. **Araç özellik/tanıtım sayfaları (EV database tarzı)** — her model için
   statik özellik sayfası (motor, boyutlar, donanım, yakıt tüketimi).
   Mevcut 35 marka/461 modellik seçim ağacına oturur. Kaynak: üretici
   teknik föyü/basın kiti (§5'teki haberlerle aynı sourcing deseni,
   telif sorunu yok). Fiyatı öne çıkarma — bölgesel/zamana bağlı, ürünün
   asıl işi değil. Bonus: Clio/Egea/Octavia gibi kayıt sayısı az olan
   modellere şikâyet verisi birikene kadar anlamlı bir sayfa kazandırır
   (bkz. madde 2).
8. **Karşılaştırma ve satın alma öncesi kontrol listesi** — iki fikir,
   ikisi de var olan veriyi yeniden paketliyor, yeni kaynak gerektirmiyor:
   model karşılaştırma (2-3 aracı bilinen arızalar + özellikler üzerinden
   yan yana koy, puan değil), ve modele özel "satın almadan önce kontrol
   listesi" (o modelin en sık bilinen arızalarından otomatik türetilir).
9. **Tasarım elden geçirme — ikinci deneme.** İlk deneme istenen
   profesyonellikte olmadı. Parça parça yamamak yerine: önce madde 6-7-8
   oturana kadar bekle (yarı bitmiş sayfaları iki kez giydirme), sonra
   tutarlı bir tipografi/boşluk sistemiyle tek geçişte yap.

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
