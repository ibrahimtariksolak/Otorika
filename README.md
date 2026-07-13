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

## Doğrulama (bu iskeletin ne kadarı test edildi)

Bu bir MVP iskeletidir; canlı bir Postgres+pgvector örneğine bu ortamda
erişim olmadığı için gerçek veritabanı işlemleri (migration çalıştırma, seed
yükleme, uçtan uca API çağrısı) yerel/Docker ortamınızda ilk kurulumda
doğrulanmalıdır. Bu ortamda doğrulananlar:

- Tüm Python modülleri sözdizimsel olarak derleniyor (`py_compile`).
- `app.models` içindeki 10 tablo ve tüm ilişkiler SQLAlchemy mapper registry
  üzerinden hatasız çözümleniyor.
- `app.main:app` 16 route ile hatasız yükleniyor (tüm router'lar doğru bağlı).
- `seed/chronic_issues_seed.json` şema doğrulamasından geçti (95 kayıt, 30 marka).
- Embedding servisi (yerel stub sağlayıcı ile) doğru boyutta (512) vektör üretiyor.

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

## Sonraki adımlar (henüz yapılmadı)

- **Servis eşleştirme / harita:** `ServiceProvider` modeli hazır ama örnek
  veri ve Mapbox entegrasyonu yok.
- **Canlı yayın (deployment):** Şu an sadece yerel geliştirme ortamı var;
  web ve mobil için henüz herkese açık bir URL yok (Vercel/Railway gibi
  seçenekler değerlendirilebilir).
- **Mobil UI cilası:** Flutter tarafında fonksiyonel akış tamamlandı, genel
  görsel/animasyon inceliği (spacing, tipografi, mikro-animasyonlar) sırada.
- **Rate limiting:** `/diagnosis` LLM çağırdığı için maliyetli; kötüye
  kullanıma karşı henüz bir sınır yok.
- **RAG'de gerçek semantik arama:** `VOYAGE_API_KEY` girilmeden
  `matched_chronic_issue_id` gerçek anlamda eşleşmez (bkz. yukarıdaki not).

## Yasal not

Kronik arıza seed verisi bağımsız/genel kamuya açık bilgiden derlenmiştir,
hiçbir üçüncü taraf sitenin (kronikarizalar.com, andcetin.com vb.) metni
kopyalanmamıştır. Detaylı yasal değerlendirme için proje spesifikasyonundaki
"Yasal ve Lisans Durumu" bölümüne bakın.
