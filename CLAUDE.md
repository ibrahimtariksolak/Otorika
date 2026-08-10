# OtoIQ — proje kılavuzu

İkinci el araç alacak kişiye, o araçta **bilinen kronik arızaları** ve
resmî muayene istatistiklerini gösteren platform. Türkçe ürün, Türkiye pazarı.

> **İsim değişikliği gündemde:** "Otorika". Karar verilmedi; TÜRKPATENT'te
> otomotiv sınıfında Otokar yakınlığı ve alan adı kontrolü bekliyor.

## Yığın ve komutlar

| | |
|---|---|
| Backend | FastAPI + PostgreSQL/pgvector, SQLAlchemy 2, Alembic |
| Web | Next.js 16 (App Router, Tailwind), `frontend/` |
| Mobil | Flutter + Riverpod + go_router, `mobile/` |
| Test | pytest (Postgres gerekir), 48'i MOT hattına ait |

```powershell
cd D:\OTOIQ; .\.venv\Scripts\activate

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

1. **MOT hattını yeniden çalıştır** — `rfr_id` köprüsü yeni düzeltildi,
   `seed/mot_stats.json` hâlâ boş. Komut `docs/DEVAM.md` §1'de.
2. **Editoryal içerik** — kayıtların ~%97'si NHTSA, yani ABD pazarı. Clio,
   Egea, Octavia, Mégane gibi Türkiye'nin en çok sürdüğü araçlarda neredeyse
   hiç kayıt yok. Kalıcı çözüm bu.
3. **Tasarım elden geçirme** — ekranlar ürünün ne bildiğini göstermiyor;
   araç kartı isim/yıl/km yazıyor, arıza sayısını değil.
4. **Embedding sağlayıcısı** — `VOYAGE_API_KEY` boş olduğu için teşhis şu an
   kronik arıza veritabanına hiç dayanmıyor (`based_on_known_chronic_issue`
   dürüstçe `false` dönüyor).
