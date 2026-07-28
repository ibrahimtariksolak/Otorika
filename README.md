# OtoIQ

Araç arıza teşhisi (RAG destekli), kronik arıza istihbaratı ve ikinci el
değerlemeyi tek veri modelinde birleştiren platform. Backend (FastAPI), web
arayüzü (Next.js) ve mobil uygulama (Flutter) aynı API'yi paylaşır. Tam ürün
konsepti için proje kökündeki `otoiq-proje-spesifikasyonu.md` dosyasına bakın.

## Proje yapısı

```
app/            FastAPI backend (aşağıda detaylı)
frontend/       Next.js 16 + Tailwind web arayüzü (bkz. frontend/README.md varsa, yoksa `cd frontend && npm run dev`)
mobile/         Flutter mobil uygulama (bkz. mobile/README.md)
alembic/        Migration'lar (elle yazılmış initial schema dahil)
seed/           Kronik arıza seed verisi (95 kayıt, markaya göre sıralı) + yükleme script'i
```

## Backend mimarisi

Modüler monolith (FastAPI). Her modül kendi router/service/model dosyalarını
taşır, ileride ayrı servislere çıkarılabilecek şekilde sınırları nettir:

```
app/
  main.py              FastAPI giriş noktası, router'ları toplar
  core/config.py        Ayarlar (pydantic-settings, .env'den okur)
  db/                    SQLAlchemy session + declarative base
  models/                Vehicle, HealthPassport, ChronicIssue, DiagnosisRequest,
                          Listing, ValuationReport, ServiceProvider, User...
  schemas/                Pydantic request/response şemaları
  services/
    diagnosis_service.py       Modül A: RAG + Claude tool-calling ile teşhis
    chronic_issue_service.py   Modül D: pgvector benzerlik araması
    embedding_service.py       Voyage AI / yerel stub embedding sağlayıcısı
    valuation_service.py       Modül B: kural tabanlı fiyat tahmini + kronik arıza riski
    health_score_service.py    Modül C: sağlık pasaportu skorlama
  api/v1/                 Route'lar (vehicles, diagnosis, chronic-issues, valuation, health-passport)
```

## Kurulum

### Docker ile (önerilen)

```bash
cp .env.example .env
# .env içine en az ANTHROPIC_API_KEY girin (VOYAGE_API_KEY boş kalabilir,
# geliştirme modunda yerel stub embedding devreye girer)
docker compose up --build
```

API `http://localhost:8000/docs` adresinde Swagger UI ile açılır.

### Docker olmadan (yerel Python + Postgres)

Postgres'in `pgvector` eklentisiyle kurulu olması gerekir.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # DATABASE_URL'i kendi Postgres'inize göre düzenleyin
alembic upgrade head
python -m seed.load_seed
uvicorn app.main:app --reload
```

> **Port notu:** `docker-compose.yml`, host makinede 5432 başka bir Postgres
> tarafından kullanıldığı için container'ın portunu host tarafında **5433**'e
> taşır (bkz. dosyadaki yorum). `docker compose up -d db` ile container'ı
> ayağa kaldırıp yerelden (Docker dışından, ör. `seed/load_seed.py` veya
> `uvicorn` ile) bağlanıyorsanız `.env` içindeki `DATABASE_URL`'in
> `localhost:5433` kullandığından emin olun — `api` container'ı içeriden
> zaten `db:5432` üzerinden konuştuğu için bu port değişikliğinden
> etkilenmez. Ayrıca Windows'ta `DATABASE_URL` adında bir **sistem/kullanıcı
> ortam değişkeni** tanımlıysa (`echo $env:DATABASE_URL` ile kontrol edin),
> pydantic-settings'te OS ortam değişkenleri `.env` dosyasından önceliklidir
> ve `.env`'deki değeri sessizce ezer.

### Web arayüzü (frontend)

```bash
cd frontend
npm install
npm run dev
```

`http://localhost:3000` adresinde açılır, backend'in `http://localhost:8000`
üzerinde çalıştığını varsayar.

### Mobil uygulama (mobile)

Flutter SDK kurulu olmalı. Detaylar ve Android emulator ağ ayarları için
`mobile/README.md` dosyasına bakın; özetle:

```bash
cd mobile
flutter pub get
flutter run
```

## Yerel LLM ile çalıştırma (ücretsiz alternatif)

Claude API yerine Ollama üzerinde çalışan DeepSeek-R1'i, aradaki formatı
çeviren bir **LiteLLM proxy** ile kullanabilirsiniz. `diagnosis_service.py`
Anthropic SDK'yı kullanmaya devam eder; tek fark, SDK'nın gerçek Anthropic
API yerine bu proxy'ye konuşmasıdır (`ANTHROPIC_BASE_URL`).

```bash
# 1. Ollama kur (ollama.com) ve modeli indir
ollama pull deepseek-r1:8b   # donanıma göre 1.5b / 7b de olabilir

# 2. LiteLLM proxy'yi kur ve bu repodaki litellm_config.yaml ile başlat
pip install 'litellm[proxy]'
litellm --config litellm_config.yaml --port 4000

# 3. .env içinde (zaten örnek olarak ayarlı):
#    ANTHROPIC_BASE_URL=http://host.docker.internal:4000   (Docker ile çalıştırıyorsanız)
#    ANTHROPIC_BASE_URL=http://localhost:4000               (Docker'sız, doğrudan uvicorn ile)
#    ANTHROPIC_MODEL=deepseek-r1
#    ANTHROPIC_API_KEY=sk-anything
```

**Bilinmesi gerekenler:**

- Ollama'nın standart DeepSeek-R1 imajları henüz güncel tool-calling şablonuna
  sahip değil; bu yüzden `diagnosis_service.py` içine bir **metin tabanlı JSON
  fallback** eklendi (`_parse_fallback_text`) — model forced tool-calling'i
  desteklemezse çıktısındaki JSON'u ayrıştırmayı dener. Yine de küçük yerel
  modellerde teşhis kalitesi ve yapılandırılmış çıktı güvenilirliği Claude'a
  göre belirgin şekilde düşüktür; bu yol öncelikle maliyetsiz geliştirme/test
  içindir, üretim için Claude API (veya güçlü bir bulut modeli) önerilir.
- Embedding (kronik arıza RAG araması) bu değişiklikten etkilenmez —
  o ayrı olarak Voyage AI veya yerel stub sağlayıcı kullanır.
- Bu ortamda gerçek bir Ollama/LiteLLM kurulumuna erişim olmadığı için bu
  entegrasyon uçtan uca test edilemedi; ilk denemede küçük ayar sorunları
  çıkabilir.

## Veritabanını büyütme (veri hattı)

Kronik arıza veritabanı üç kaynaktan beslenir. Üçü de `seed/` altındaki
script'lerle yönetilir ve hepsi aynı JSON formatını üretir, böylece
`load_seed.py` hiçbir değişiklik gerektirmeden hepsini yükler.

### 1) NHTSA — resmi ABD şikayet veritabanı (ücretsiz, anahtarsız)

```bash
# Aşama 1: ham şikayetleri çek ve (marka, model, motor, bileşen) bazında grupla.
# Yanıtlar seed/.nhtsa_cache/ altına yazılır; yarıda kesilirse kaldığı yerden devam eder.
python -m seed.nhtsa_ingest --years 2018-2022            # dar bir aralıkla başlayın
python -m seed.nhtsa_ingest --brands Ford,Toyota,Volvo   # tek tek marka da denenebilir

# Aşama 2: grupları kronik arıza kaydına çevir. VARSAYILAN MOD ÜCRETSİZDİR --
# hiçbir API'ye istek atmaz, hiçbir kredi harcamaz.
python -m seed.nhtsa_to_seed

# Aşama 3: veritabanına yükle
python -m seed.load_seed --dry-run        # önce ne yükleneceğini gör
python -m seed.load_seed
```

**Maliyet:** `nhtsa_to_seed.py` varsayılan olarak `--mode template` ile çalışır
ve **hiçbir Anthropic API çağrısı yapmaz** — başlık ve olası neden, bileşen
kategorisine göre önceden yazılmış Türkçe şablonlardan (`seed/nhtsa_config.py`
içindeki `COMPONENT_CAUSE_TR` sözlüğü) üretilir; belirti cümlesi şikayet
sayısı ve kaza/yangın/yaralanma bayraklarından deterministik yazılır. Maliyet
tahmini alanları (bilinmeyen bir rakamı uydurmamak için) boş bırakılır.

İsterseniz daha akıcı Türkçe metin ve gerçek maliyet tahmini için opsiyonel
`--mode llm` de var — bu, her grup için Claude'a bir istek atar ve **Anthropic
API kredisi harcar**:

```bash
python -m seed.nhtsa_to_seed --mode llm --limit 25   # önce küçük bir grupla dene
```

Bu akışın bilinçli tasarım kararları:

- **Marka filtresi.** `seed/nhtsa_config.py` içindeki `BRAND_MAP`'te olmayan
  markalar (Buick, GMC, Ram gibi Türkiye'de satılmayanlar) hiç işlenmez.
- **Model adı çevirisi.** ABD'de farklı isimle satılan modeller Türkiye
  adına çevrilir (`Escape → Kuga`, `Rogue → X-Trail`, `Fit → Jazz`).
- **Güven seviyesi LLM'e bırakılmaz.** `confidence`, şikayet sayısından
  deterministik hesaplanır (15+ → high, 6+ → medium, altı → low) ve
  `verification_count` gerçek şikayet sayısıdır — uydurma değil.
- **Halüsinasyon freni.** Şablon modunda her cümle doğrudan sayısal veriden
  (bileşen adı, şikayet sayısı, güvenlik bayrakları) türetilir — uydurma
  riski yoktur. LLM modunda ayrıca "sadece verilen şikayetlere dayan" denir ve
  "bu şikayetler tutarlı bir arızaya işaret etmiyor" diyebilmesi için bir
  `is_coherent_issue` alanı vardır; false dönen gruplar atılır.
- **Kaynak şeffaflığı.** Bu kayıtlar `source_type="nhtsa"` ile işaretlenir ve
  `source_note` alanında kaç şikayete dayandığı ile "ABD pazarı verisidir"
  uyarısı yazar.

> ⚠️ NHTSA verisi ABD pazarına aittir. Türkiye'de yaygın olan Dacia, Opel,
> Peugeot, Citroen, Skoda, Seat, Renault ve Tofaş bu kaynakta **yoktur**;
> o markalar için elle yazılmış editoryel seed ve kullanıcı bildirimleri
> tek kaynaktır.

### 2) Marka / model / motor ağacı

`frontend/src/lib/car-data.ts` ve `mobile/lib/core/data/car_data.dart` artık
**elle düzenlenmez** — ikisi de `seed/car_tree.json`'dan üretilir:

```bash
python -m seed.build_car_tree --emit                 # iki dosyayı yeniden üret
python -m seed.build_car_tree --merge-nhtsa --emit   # NHTSA modellerini de ekle
python -m seed.build_car_tree --merge-nhtsa --dry-run # neyin ekleneceğini gör
```

Bu değişikliğin sebebi somut bir hatadır: iki liste zaten kaymıştı (web'de
`Tofaş / Şahin`, mobilde ASCII `Tofas / Sahin`). Tek kaynaktan üretim bu
sınıf hatayı yapısal olarak imkânsız kılar. Birleştirme yalnızca **ekler**,
asla silmez; küratörlüğü elle yapılmış Türkiye listesi korunur.

### 3) Kullanıcı bildirimleri (crowdsource)

`POST /api/v1/issue-reports` ile kullanıcı arıza bildirir; web'de
`/report-issue` sayfası bu akışı sunar ve kullanıcı kendi bildirimlerinin
durumunu görür.

Bildirimler `chronic_issue_reports` tablosunda **moderasyon bekler** ve
onaylanana kadar aramalarda görünmez. Bu kasıtlıdır: doğrulanmamış iddialar
doğrudan `chronic_issues` tablosuna yazılsaydı, RAG teşhis motoru bunları
"bilinen kronik arıza" diye Claude'a bağlam olarak verirdi ve projenin
"kanıta dayalı teşhis" iddiası çökerdi. Şema seviyesinde de garanti altındadır:
`IssueReportCreate` şemasında `is_approved` alanı **yoktur**, dolayısıyla bir
kullanıcı gövdeye ekleyerek kendi bildirimini onaylatamaz (bkz.
`tests/test_issue_reports.py::test_user_cannot_self_approve_report`).

Uç nokta kullanıcı başına **saatte 20 bildirim** ile sınırlıdır (spam kontrolü;
teşhisten yüksek çünkü LLM maliyeti yok).

## Doğrulama (bu iskeletin ne kadarı test edildi)

Bu bir MVP iskeletidir; canlı bir Postgres+pgvector örneğine bu ortamda
erişim olmadığı için gerçek veritabanı işlemleri (migration çalıştırma, seed
yükleme, uçtan uca API çağrısı) yerel/Docker ortamınızda ilk kurulumda
doğrulanmalıdır. Bu ortamda doğrulananlar:

- Tüm Python modülleri sözdizimsel olarak derleniyor (`py_compile`), `ruff`
  kontrolünden geçiyor.
- `app.models` içindeki 10 tablo ve tüm ilişkiler SQLAlchemy mapper registry
  üzerinden hatasız çözümleniyor.
- `app.main:app` 22 route ile hatasız yükleniyor (tüm router'lar doğru bağlı).
- `seed/chronic_issues_seed.json` şema doğrulamasından geçti (95 kayıt, 30 marka);
  tüm kayıtların `source_type`/`confidence` değerleri enum'larla uyumlu.
- `seed/load_seed.py` çoklu dosya okuma, `_skipped` kayıt eleme ve eksik alan
  eleme davranışları sentetik veriyle doğrulandı.
- `seed/build_car_tree.py` TS ve Dart dosyalarını üretiyor; NHTSA birleştirme
  mantığı sahte cache ile test edildi (model adı bozulmuyor, ABD-only markalar
  sızmıyor, `Escape → Kuga` çevirisi çalışıyor).
- Embedding servisi (yerel stub sağlayıcı ile) doğru boyutta (512) vektör üretiyor.
- `pytest --collect-only`: 20 test toplanıyor (6'sı yeni `issue-reports` testi).
- NHTSA API'sinin gerçek yanıt şeması canlı istekle doğrulandı (alan adları,
  `components` alanının virgülle ayrılmış olabilmesi, model adlarının donanım
  eki içermesi).

Doğrulanamayan (gerçek Postgres gerektiren): Alembic migration'ın gerçekten
uygulanması, pgvector benzerlik sorgusunun gerçek veriyle çalışması, Claude
API'ye gerçek bir çağrı yapılması (API anahtarı gerektirir). İlk kurulumda
`alembic upgrade head` ve `python -m seed.load_seed` komutlarını çalıştırıp
`/docs` üzerinden birkaç uç noktayı denemenizi öneririz.

## Auth

`POST /api/v1/auth/register` ve `POST /api/v1/auth/login` ile kullanıcı
oluşturup JWT alınır. `vehicles` ve `diagnosis` uç noktaları artık
`Authorization: Bearer <token>` header'ı gerektirir; araç sahipliği sunucu
tarafında doğrulanır (başka bir kullanıcının aracına erişim 404 döner).

`POST /api/v1/diagnosis` ayrıca kullanıcı başına **saatte 10 istek** ile
sınırlıdır (bkz. `app/core/rate_limit.py`) — LLM çağırdığı için maliyetli
olduğundan kötüye kullanıma karşı basit, bellek-içi bir rate limiter
uygulanır. Limit aşılırsa `429 Too Many Requests` + `Retry-After` header'ı
döner. Not: Bu limiter process içi state tutar; tek instance'lı bir
dağıtımda (mevcut MVP kapsamı) doğru çalışır, çoklu-instance ölçeklendirme
gerekirse paylaşımlı bir backend'e (Redis) geçilmelidir.

## Test çalıştırma

Testler gerçek bir Postgres+pgvector veritabanına karşı çalışır (bkz.
`tests/conftest.py`). Bir kere:

```bash
docker compose up -d db
docker compose exec db psql -U otoiq -c "CREATE DATABASE otoiq_test;"
pip install -r requirements.txt
pytest -v
```

Farklı bir bağlantı için `TEST_DATABASE_URL` ortam değişkenini ayarlayın.
`.github/workflows/ci.yml`, her push/PR'da aynı testleri geçici bir
pgvector container'ına karşı otomatik çalıştırır.

## PyCharm ile test etme

Kök dizindeki `requests.http` dosyası, PyCharm'ın yerleşik HTTP Client'ı
içindir. `http-client.env.json`'daki **dev** environment'ı seçip istekleri
sırayla (▶ ikonuyla) çalıştırın — login isteği token'ı, vehicle create
isteği vehicle_id'yi otomatik olarak sonraki isteklere taşır.

## Canlı yayına alma (deployment)

Backend için **Railway**, frontend için **Vercel** önerilir — ikisi de bu
projenin mevcut yapısıyla (Dockerfile, Next.js) doğrudan uyumlu ve ücretsiz
katmanları MVP için yeterlidir. Hesap oluşturma, ödeme bilgisi girme ve
"Deploy" tuşuna basma gibi adımlar güvenlik nedeniyle sizin tarafınızdan
yapılmalı; buradaki adımlar bir rehber niteliğindedir.

### 1) Backend — Railway

1. [railway.app](https://railway.app)'te hesap oluşturun (GitHub ile giriş
   yapılabilir).
2. **New Project → Deploy from GitHub repo** ile `otoiq` reponuzu seçin.
   Railway kök dizindeki `Dockerfile`'ı otomatik algılar (`railway.toml` ile
   build/healthcheck ayarları da hazır).
3. Postgres için Railway'in **managed Postgres eklentisi pgvector
   içermez** — bunun yerine docker-compose'daki gibi ayrı bir servis olarak
   `pgvector/pgvector:pg16` Docker image'ını ekleyin: **New → Docker Image**
   → `pgvector/pgvector:pg16`, ortam değişkenleri `POSTGRES_USER=otoiq`,
   `POSTGRES_PASSWORD=<güçlü bir şifre>`, `POSTGRES_DB=otoiq`.
4. API servisinin ortam değişkenlerini girin:
   - `DATABASE_URL` → `postgresql+psycopg://otoiq:<şifre>@<db-servis-adı>.railway.internal:5432/otoiq`
     (Railway'in private network adresi; db servisinin Railway panelinde
     gösterilen adını kullanın)
   - `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`
   - `JWT_SECRET` → **mutlaka** rastgele/güçlü bir değerle değiştirin,
     varsayılan `CHANGE_ME_IN_PRODUCTION` üretimde güvensizdir
   - `ENVIRONMENT=production`
   - `CORS_ORIGINS` → aşağıda Vercel adımından sonra frontend URL'iniz
     belli olunca bunu girin (ör. `https://otoiq.vercel.app`)
5. İlk deploy sonrası migration ve seed yükleme gerekir — Railway CLI ile:
   ```bash
   railway run alembic upgrade head
   railway run python -m seed.load_seed
   ```
6. Railway'in size verdiği herkese açık URL'i (`https://....up.railway.app`)
   not edin — bu, frontend'in `NEXT_PUBLIC_API_URL` değeri olacak
   (sonuna `/api/v1` eklemeyi unutmayın).

### 2) Frontend — Vercel

1. [vercel.com](https://vercel.com)'da hesap oluşturun (GitHub ile).
2. **New Project** → reponuzu seçin → **Root Directory**'yi `frontend`
   olarak ayarlayın (repo monorepo yapıda olduğu için bu adım önemli,
   aksi halde Vercel kökte `package.json` bulamaz).
3. **Environment Variables**'a ekleyin:
   `NEXT_PUBLIC_API_URL = https://<railway-backend-url>/api/v1`
4. Deploy edin. Vercel size bir URL verecek (ör. `https://otoiq.vercel.app`).
5. Bu URL'i Railway'deki `CORS_ORIGINS` değişkenine geri yazıp backend'i
   yeniden deploy edin (adım 4'ün son maddesi) — aksi halde frontend,
   backend'e CORS hatasıyla erişemez.

### Notlar

- Mobil uygulama (Flutter) için bu adımdan sonra `mobile/lib/core/api/api_client.dart`
  içindeki `_resolveBaseUrl()` fonksiyonunu (veya `--dart-define=API_BASE_URL=...`
  ile build alarak) canlı backend URL'ine yönlendirmeniz gerekir — şu an yalnızca
  yerel geliştirme (`localhost`/`10.0.2.2`) adreslerine bakıyor.
- Bu adımlar bu ortamda gerçek bir Railway/Vercel hesabına erişim
  olmadığından uçtan uca test edilemedi; ilk denemede küçük ayar sorunları
  (ör. private network adres formatı) çıkabilir, karşılaşırsan birlikte
  çözeriz.
- **Servis eşleştirme / harita:** `ServiceProvider` modeli hazır ama örnek
  veri ve Mapbox entegrasyonu yok (kapsam dışı bırakıldı).
- **RAG'de gerçek semantik arama:** `VOYAGE_API_KEY` girilmeden
  `matched_chronic_issue_id` gerçek anlamda eşleşmez (kapsam dışı bırakıldı,
  bkz. yukarıdaki not).

## Yasal not

Kronik arıza seed verisi bağımsız/genel kamuya açık bilgiden derlenmiştir,
hiçbir üçüncü taraf sitenin (kronikarizalar.com, andcetin.com vb.) metni
kopyalanmamıştır. Detaylı yasal değerlendirme için proje spesifikasyonundaki
"Yasal ve Lisans Durumu" bölümüne bakın.
