<p align="center">
  <img src="docs/brand/wordmark-on-dark.svg" alt="Otorika" width="360">
</p>

<p align="center">
  <strong>İkinci el araç almadan önce, o modelin bilinen arızalarını görün.</strong><br>
  Kronik arıza kayıtları, resmî muayene istatistikleri ve Türkçe arıza kodu sözlüğü. Açık kaynak.
</p>

<p align="center">
  <a href="LICENSE">MIT lisansı</a> ·
  <a href="CONTRIBUTING.md">Katkı rehberi</a> ·
  <a href="SECURITY.md">Güvenlik</a> ·
  <a href="THIRD_PARTY_NOTICES.md">Üçüncü taraf lisansları</a>
</p>

---

<p align="center">
  <img src="docs/screenshots/web-home.png" alt="Otorika web ana sayfası" width="100%">
</p>

## Otorika nedir?

İkinci el araç alacak kişi çoğu zaman şunu bilmez: almayı düşündüğü modelin,
motorun ya da şanzımanın **bilinen** bir zaafı var mı? Otorika bu soruyu
kaynaklı kayıtlarla cevaplar:

- **Satın alma öncesi rapor.** Bir modelin kronik arıza kayıtları sistemlere
  ayrılmış hâlde. Her kaydın kaynağı ve seçtiğiniz motora ait olup olmadığı
  ayrıca yazar. Rapor satıcıya sorulacak soruları ve yazdırılabilir bir
  ekspertiz kontrol listesini de içerir.
- **Resmî muayene istatistikleri.** İngiltere'nin zorunlu araç muayenesi (MOT)
  sonuçlarından, o modelin aynı yaştaki tüm araçlara göre hangi sistemlerde
  saptığı.
- **Arıza kodu sözlüğü.** OBD cihazının okuduğu `P0299`, `U0100` gibi kodların
  Türkçe anlamı, aciliyeti ve olası nedenleri. Sözlükte 249 jenerik kod var;
  olmayan kodlar da yapısal olarak çözülür ("üreticiye özel şanzıman kodu").
- **Karşılaştırma.** İki ya da üç modeli sistem sistem yan yana koyar.
  Kazanan ilan edilmez.
- **Garaj ve bakım kaydı.** Kendi araçlarınızın bakım ve masraf geçmişi.

Web (Next.js) ve mobil (Flutter) aynı FastAPI backend'ini kullanır.

| Web | Mobil |
|---|---|
| <img src="docs/screenshots/web-report.png" alt="Satın alma öncesi rapor (web)"> | <img src="docs/screenshots/mobile-report.png" alt="Satın alma öncesi rapor (mobil)" width="260"> |
| <img src="docs/screenshots/web-dtc.png" alt="Arıza kodu sözlüğü (web)"> | <img src="docs/screenshots/mobile-dtc.png" alt="Arıza kodu sözlüğü (mobil)" width="260"> |

<p align="center">
  <img src="docs/screenshots/mobile-home.png" alt="Mobil ana ekran" width="260">
</p>

## Duruşumuz

Bunlar tercih değil, kodda testlerle korunan kurallar. Katkı verirken de
geçerlidir.

- **Puan verilmez.** Şikâyet sayısı bir kesrin yalnızca payıdır; yolda kaç
  aracın olduğunu bilmiyoruz. Bir "güvenilirlik skoru" aslında satış hacmini
  ölçerdi: en çok satan model en "riskli" görünürdü. Bu yüzden skor kolonları
  veritabanından kaldırıldı.
- **Kıyassız oran yayınlanmaz.** "%18 fren kusuru" tek başına anlamsızdır. Her
  muayene oranının yanında aynı yaştaki tüm araçların oranı durur.
- **"Veri yok" demek "sorun yok" demek değildir.** Kayıt yoksa rapor bunu
  açıkça yazar.
- **Ölçülmemiş şey ölçülmüş gibi sunulmaz.** Muayene motora ve şanzımana
  bakmaz; rapor bu sistemler için muayene verisi olmadığını söyler.
- **Sessiz başarısızlık yok.** Veri hattı boş çıktı üretip "başarıyla"
  bitmek yerine durur, sebebi ve çözümü yazar.

## Kapsam, açıkça

Kronik arıza kayıtlarının büyük çoğunluğu (~%97) ABD'nin NHTSA şikâyet
veritabanından geliyor. Renault, Fiat, Dacia, Peugeot gibi ABD'de satılmayan
markalarda kayıt az. Türkiye'nin en çok sürdüğü araçların bir kısmı için
rapor bugün ince.

Bu boşluk **editoryal kayıtlarla** kapanıyor. Her kayıt en az iki bağımsız
kaynakla elle girilir ve LLM'e ürettirilmez. Öncelik listesini
`python -m scripts.coverage_gaps` verir. Nasıl katkı verileceği
[CONTRIBUTING.md](CONTRIBUTING.md) dosyasında anlatılıyor.

> **LLM yok.** Otorika bu sürümde hiçbir dil modeli kullanmıyor. Rapor,
> muayene istatistikleri, arıza kodu sözlüğü ve kronik arıza listesi
> tamamen deterministiktir. Eski LLM teşhis kodu backend'de duruyor ama
> varsayılan olarak kapalı (`LLM_ENABLED=false`); kapalıyken teşhis uçları
> 503 döner. Web ve mobil arayüz teşhis göstermez.

## Proje yapısı

```
app/            FastAPI backend (aşağıda detaylı)
frontend/       Next.js 16 + Tailwind web arayüzü
mobile/         Flutter mobil uygulama (bkz. mobile/README.md)
alembic/        Migration'lar
seed/           Veri hatları: NHTSA, DVSA MOT, editoryal kayıtlar
scripts/        Yardımcı araçlar (coverage_gaps: editoryal öncelik listesi)
tests/          pytest (gerçek Postgres + pgvector gerektirir)
docs/           Marka dosyaları, ekran görüntüleri, oturum devri notları
```

## Backend mimarisi

Modüler monolit (FastAPI). Her modül kendi router, servis ve model
dosyalarını taşır:

```
app/
  main.py                     FastAPI giriş noktası, router'ları toplar
  core/config.py              Ayarlar (pydantic-settings, .env'den okur)
  models/                     Vehicle, ChronicIssue, InspectionStat, NewsItem, User...
  schemas/                    Pydantic request/response şemaları
  services/
    vehicle_report_service    Satın alma öncesi rapor (LLM yok)
    chronic_issue_service     Kronik arıza arama (pgvector; anahtar yoksa boş döner)
    inspection_stat_service   Muayene (UK MOT) istatistiklerini rapora hazırlar
    dtc_service, dtc_dictionary  Arıza kodu çözümleyici ve Türkçe sözlük
    diagnosis_service         LLM teşhisi -- varsayılan KAPALI (LLM_ENABLED)
  api/v1/                     Route'lar
```

## Tasarım

Web ve mobil aynı palet ve kurallarla çalışır (`frontend/src/app/globals.css`,
`mobile/lib/core/theme/app_theme.dart`):

- Sıcak, yumuşak koyu tema: kahve tonlu kömür zemin, krem metin, turuncu
  birincil eylem.
- Gradyan, bulanık cam ve parlama yok; ayrım 1px çizgi ve boşlukla yapılır.
- Hareketli arka plan yalnızca web ana sayfasının karşılama bölümünde var. Bu
  bölüm `prefers-reduced-motion` ayarına uyar ve sekme gizlenince durur.
- Font: Nunito (gövde ve başlık), IBM Plex Mono (arıza kodları ve sayılar).
- Logo dosyaları: `docs/brand/`. Mobil logo aynı koordinatlarla
  `CustomPainter` ile çizilir.

## Kurulum

### Docker ile (önerilen)

```bash
cp .env.example .env          # LLM anahtarı GEREKMEZ
docker compose up -d db api
docker compose exec api alembic upgrade head
docker compose exec api python -m seed.load_seed
```

API, `http://localhost:8000/docs` adresinde Swagger UI ile açılır. `.env`
değiştiğinde `docker compose up -d --force-recreate api` gerekir; `restart`
env dosyasını yeniden okumaz.

### Docker olmadan (yerel Python + Postgres)

Postgres'in `pgvector` eklentisiyle kurulu olması gerekir. Python 3.12
önerilir (CI ve üretim 3.12).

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
> taşır. Yerelden bağlanıyorsanız `.env` içindeki `DATABASE_URL`'in
> `localhost:5433` kullandığından emin olun. Windows'ta `DATABASE_URL` adında
> bir sistem ortam değişkeni tanımlıysa `.env`'deki değeri sessizce ezer
> (`echo $env:DATABASE_URL` ile kontrol edin).

### Web arayüzü (frontend)

```bash
cd frontend
npm install
npm run dev          # http://localhost:3000, backend'i localhost:8000'de bekler
```

### Mobil uygulama (mobile)

Flutter SDK kurulu olmalı. Android emulator ağ ayarları için
`mobile/README.md` dosyasına bakın.

```bash
cd mobile
flutter pub get
flutter run          # fiziksel cihaz: --dart-define=API_BASE_URL=http://<ip>:8000/api/v1
```

### İsteğe bağlı: LLM teşhisini açmak

Varsayılan olarak kapalıdır ve arayüzde karşılığı yoktur. Backend'de denemek
için `.env` içinde `LLM_ENABLED=true` ve `ANTHROPIC_API_KEY` ayarlayın. Yerel
bir model için `litellm_config.yaml` dosyasının başındaki notlara bakın.
Üretimde vetlenmemiş bir LLM ucu (`ANTHROPIC_BASE_URL`) KVKK gerekçesiyle
reddedilir (bkz. `app/core/config.py`).

## Satın alma öncesi rapor

`GET /api/v1/vehicle-report?brand=Peugeot&model=308&engine_code=1.2%20PureTech&year=2018&mileage_km=120000`

İkinci el alacak kullanıcı için tek ekranlık rapor üretir. Hesap gerektirmez.
Döndürdüğü bölümler:

| Alan | İçerik |
|---|---|
| `overall_score` | 0-100 genel risk skoru (yüksek = iyi) |
| `verdict` | `alinabilir` / `pazarlikla_alinir` / `dikkatli_olun` / `veri_yok` |
| `category_scores` | Motor, şanzıman, süspansiyon, elektrik, fren, yakıt, gövde kırılımı |
| `top_risks` | En çok doğrulanmış 5 kayıt |
| `seller_questions` | Satıcıya sorulacak sorular — kayıtlardan türetilir |
| `inspection_checklist` | Muayene/test sürüşü kontrol listesi |
| `data_confidence` | Raporun kaç kayda dayandığının dürüst özeti |

**Bu uç noktada LLM çağrısı yoktur.** Bilinçli bir karar: rapor her açılışta
yeniden üretiliyor; LLM'e bağlamak her sorguda ücret harcamak, aynı araç için
farklı cevaplar üretmek ve kaynağı gösterilemeyen iddialar ortaya atmak
demekti. Bunun yerine rapordaki her cümle mevcut `chronic_issues` kayıtlarından
türetiliyor — yani her ifadenin arkasında `verification_count` ve `source_note`
ile izlenebilir bir kayıt var. Bu aynı zamanda raporun **test edilebilir**
olmasını sağlıyor (bkz. `tests/test_vehicle_report.py::test_report_is_deterministic`).

Skorlama üç çarpana dayanır: kaydın güven seviyesi, aracın kilometresi
(150.000 ve 250.000 km eşikleri) ve yaşı (8 ve 15 yıl eşikleri). Kaydı olmayan
kategoriler de 100 puanla listelenir — kullanıcı "elektrik tarafı temiz"
bilgisini de görmelidir.

### Sorgulama geçmişi

Rapor uç noktası hesap gerektirmez, ancak `Authorization` header'ı
gönderilirse sorgu kullanıcının geçmişine kaydedilir
(`GET/DELETE /api/v1/report-queries`). Geçersiz/bayat token 401 ile
reddedilmez, yok sayılır — kullanıcının token'ı eskidi diye herkese açık
bir sayfanın kırılması doğru olmaz (bkz. `get_current_user_optional`).

Raporun **kendisi saklanmaz**, yalnızca girdi ve özet sonuç. Rapor
deterministik üretildiği için aynı girdiyle her zaman yeniden hesaplanabilir;
böylece veritabanı büyüdükçe eski sorgu da güncel veriyle iyileşir. Kullanıcı
başına son 50 sorgu tutulur.

### Arıza kategorilendirmesi

Kategorilendirme (`app/services/issue_category.py`) da deterministiktir:
NHTSA kayıtlarında kaynağın kendi bileşen sınıflandırması, diğerlerinde
ağırlıklı Türkçe anahtar kelime puanlaması kullanılır. Ağırlıklandırma
(başlık 3, belirti 2, neden 1) ölçülmüş bir hatayı düzeltmek için eklendi:
basit "ilk eşleşen kazanır" yaklaşımında "Triger kayışı erken aşınma" kaydı,
açıklamasında "turbo" geçtiği için yakıt sistemine düşüyordu.

## Arıza kodu (OBD/DTC) sözlüğü

`GET /api/v1/dtc/{code}?brand=Peugeot&model=308`

Hesap gerektirmez, LLM çağrısı yoktur. Kod yapısı SAE J2012 ile
standartlaştırılmış olduğundan çözümleme tamamen deterministiktir — kodun
kendisi anlamını taşır:

```
P 0 3 01
│ │ │ └── belirli arıza (silindir 1 tekleme)
│ │ └──── alt sistem (ateşleme sistemi)
│ └────── 0/2 = jenerik, 1/3 = üreticiye özel
└──────── sistem ailesi: P powertrain, B body, C chassis, U network
```

Bu sayede **sözlükte olmayan bir kod için bile** yapısal bir açıklama
üretilir ("üreticiye özel şanzıman kodu") — "bilmiyorum" demek yerine
gerçekten yardımcı olan bir cevap. Yanıttaki `is_known` alanı, açıklamanın
sözlükten mi yoksa yapısal çıkarımdan mı geldiğini söyler; arayüz bunu
göstererek tahmini kesin bilgi gibi sunmaz.

Önemli ayrıntı: **P ailesinin tamamı "motor" değildir.** P07xx şanzıman,
P01xx yakıt sistemi kodudur; kategori eşlemesi alt sisteme göre yapılır, bu
da rapordaki kategori skorunu doğru besler.

`brand` verilirse kodun anlamı semantik arama sorgusuna çevrilir ve o araçta
eşleşen kronik arıza kayıtları da döner — yani `P0299` girdisi doğrudan
"bu araçta bununla ilgili bilinen bir sorun var mı" sorusunun cevabına bağlanır.

## "Ben de yaşadım" onay akışı

```
GET    /api/v1/chronic-issues/{id}/confirmations   oy özeti (hesapsız)
PUT    /api/v1/chronic-issues/{id}/confirmations   oy ver / güncelle
DELETE /api/v1/chronic-issues/{id}/confirmations   oyu geri çek
```

Topluluk katmanının soğuk başlangıç problemini kırmak için: boş bir forma
arıza metni yazmak yüksek sürtünmeli bir istektir, mevcut bir kayda tek
dokunuşla oy vermek düşük. Bu yüzden topluluk katmanının ilk adımı serbest
metin bildirimi (`/issue-reports`) değil, bu akıştır.

Üç tasarım kararı:

- **Kullanıcı başına tek oy**, veritabanı seviyesinde `UniqueConstraint` ile.
  Uygulama katmanındaki kontrol yeterli değil — eş zamanlı iki istek aynı
  kullanıcıdan iki oy yazabilirdi.
- **Oylar `verification_count`'a doğrudan yazılmaz.** O alan NHTSA'dan gelen
  şikayet sayısını taşıyor (kaynak veri); kullanıcı oyları ayrı bir sinyal.
  İkisini aynı sayaca karıştırmak "bu sayı nereden geliyor" sorusunu
  cevaplanamaz hale getirirdi. Arayüzde de ayrı gösterilirler.
- **Olumsuz oy da saklanır.** Yalnızca olumlu oy toplamak, bir kaydın aslında
  yaygın *olmadığı* bilgisini kaybetmek demekti — bu bilgi alıcı için en az
  diğeri kadar değerli.

`PUT` kullanılmasının sebebi işlemin idempotent olması: aynı çağrının iki kez
yapılması iki oy üretmez, aynı sonucu verir.

## Yönetici paneli ve moderasyon

```
GET  /api/v1/admin/issue-reports?status=pending   moderasyon kuyruğu
POST /api/v1/admin/issue-reports/{id}/approve     onayla + kronik arıza kaydına çevir
POST /api/v1/admin/issue-reports/{id}/reject      gerekçeyle reddet
GET  /api/v1/admin/stats                          genel sayaçlar
GET  /api/v1/admin/stats/top-vehicles             en çok sorgulanan araçlar
```

### Arayüz: ayrı bir alan

Yönetici paneli kullanıcı arayüzünün bir sekmesi değil, kendi düzeni olan
ayrı bir alandır:

```
/admin              genel bakış (istatistikler, veri boşlukları)
/admin/moderation   bildirim kuyruğu
```

- **Kendi navigasyonu var** (`AdminNav`). Kullanıcı menüsü (`Navbar` /
  `DashboardNav`) yönetici sayfalarında hiç render edilmez.
- **Görsel olarak ayrışır**: üstte marka renginde şerit ve "YÖNETİCİ"
  etiketi. Hangi alanda olduğunu her an belli eder — yanlışlıkla üretim
  verisi üzerinde işlem yapmayı zorlaştıran basit ama etkili bir işaret.
- **Yetki kontrolü layout seviyesinde** (`app/admin/layout.tsx`). Yeni bir
  admin sayfası eklendiğinde korumayı eklemeyi unutmak mümkün değil.
- **Giriş her sayfadan erişilebilir**: admin rolündeki kullanıcı, hem genel
  menüde hem panel menüsünde "Yönetici" bağlantısını görür. Yalnızca
  "Araçlarım" altından ulaşılması, yönetim işini kullanıcı akışının içine
  gömüyordu.
- Sayfalar `robots: noindex` ile işaretlidir.

### İlk yöneticiyi oluşturma

```bash
python -m scripts.make_admin ornek@eposta.com
python -m scripts.make_admin --list          # mevcut yöneticiler
python -m scripts.make_admin ornek@eposta.com --revoke
```

Rol yükseltme **bilinçli olarak arayüzde yok.** "Kullanıcıyı admin yap"
düğmesi, bir admin hesabı ele geçirildiğinde saldırganın kalıcılık sağlaması
için doğrudan bir araç olurdu. İlk yöneticinin sunucuya erişimi olan kişi
tarafından oluşturulması yerleşik yaklaşımdır.

### Güvenlik sınırı nerede

Yetkilendirmenin tek gerçek sınırı backend'deki `require_admin`
dependency'sidir. Arayüzdeki `AdminGuard` ve gizlenen menü bağlantısı
**güvenlik önlemi değildir** — kullanıcı `/admin` adresine elle gidebilir ya
da API'yi doğrudan çağırabilir. Bu ayrım `tests/test_admin.py` içinde
sabitlenmiştir: normal kullanıcı her admin uç noktasından **403** alır (401
değil — kimliği doğrulanmış, sorun yetki; 401 dönseydi istemci kullanıcıyı
gereksiz yere tekrar girişe yönlendirirdi).

### Onayın anlamı

Onaylama, bildirimi işaretlemekle kalmaz: girilen alanlarla **yeni bir kronik
arıza kaydı oluşturur** (embedding dahil) ve kayıt anında aramalarda çıkmaya
başlar. Kullanıcının ham metni olduğu gibi yayınlanmaz; moderatör başlığı,
belirtiyi ve olası nedeni düzenleyerek gönderir — veritabanının kalite
iddiasının pratikteki karşılığı bu adımdır.

Oluşan kayıt `source_type="community"` ile işaretlenir ve
`verification_count=1` ile başlar; sayı "ben de yaşadım" oylarıyla gerçekten
artar. Aynı bildirim iki kez onaylanamaz (409) — aksi halde iki kronik arıza
kaydı oluşurdu.

Her karar denetim izi bırakır: `moderated_by_id` ve `moderated_at`. "Bu kayıt
neden ve kim tarafından onaylandı" sorusunun cevabı olmadan moderasyon hesap
verebilir değildir. Ret gerekçesi zorunludur.

## Bakım / gider takibi

```
POST   /api/v1/vehicles/{id}/maintenance          yeni kayıt
GET    /api/v1/vehicles/{id}/maintenance          kayıtları listele
GET    /api/v1/vehicles/{id}/maintenance/summary  kayıt sayısı, toplam gider, son bakım
DELETE /api/v1/vehicles/{id}/maintenance/{rec_id} kaydı sil
```

Araç günlüğü: yapılan bakımlar, değişen parçalar, km, tarih, tutar. Teşhis
tek seferlik bir işlemdir, bakım kaydı süreklidir — kullanıcıyı uygulamaya
geri getiren asıl özellik budur. Ayrıca satarken "tam bakım geçmişi"
çıktısı üretilebilir.

Tüm uç noktalar araç sahipliğini doğrular; başkasının aracına erişim **404**
döner (403 değil — 403, o aracın var olduğunu sızdırırdı). Bakım kaydındaki
kilometre aracın kayıtlı kilometresinden büyükse araç da güncellenir, küçükse
dokunulmaz (eski tarihli bir kayıt aracın km'sini geri almamalı).

Bakım türleri (`MaintenanceType`) kronik arıza kategorileriyle bilinçli
olarak örtüşür — ileride "bu araca şanzıman bakımı yapılmış mı" sorusunu
kronik arıza kaydıyla eşleştirebilmek için.

## Veritabanını büyütme (veri hattı)

Veritabanı **birbirini tamamlayan** kaynaklardan beslenir. "Tamamlayan"
kelimesi burada gevşek kullanılmıyor: hiçbir kaynak Türkiye pazarının
tamamını kapsamıyor ve hangisinin neyi kapsadığı tek yerde tanımlı —
`seed/tr_market.py`.

| Kaynak | Ne verir | Kapsam | Lisans |
|---|---|---|---|
| NHTSA (ABD) | Şikayet: motor, şanzıman, elektronik | 46 markanın **28**'i | Kamu malı (`us-pd`) |
| UK MOT | **Ölçüm**: fren, süspansiyon, korozyon, emisyon | 46 markanın **42**'si | OGL v3.0 (atıf zorunlu) |
| Crowdsource | TR'ye özel her şey | Tümü | Kendi verimiz |

**Kritik boşluk:** Renault, Peugeot, Škoda, Citroën, Opel, Dacia, Seat,
Cupra, DS, MG, BYD, Omoda, Jaecoo, KG Mobility ve Alpine ABD'de
satılmadığı için NHTSA'da **hiç kaydı yok** — yani pazarın en hacimli
markaları. Bunlar yalnızca MOT hattıyla dolar. Buna karşılık Togg, Chery
ve Hongqi hiçbir yabancı açık veri kaynağında yok; onlar için tek kaynak
kullanıcı bildirimidir.

Kapsamı kendiniz görmek için:

```python
from seed.tr_market import brands_without_external_source, mot_brand_map
```

### 1) NHTSA — resmi ABD şikayet veritabanı (ücretsiz, anahtarsız)

**Önerilen: toplu dosya.** API'yi marka×model×yıl gezmek saatler sürer;
tek ZIP indirmek dakikalar.

```bash
python -m seed.nhtsa_bulk --download --years 2012-2024
python -m seed.nhtsa_to_seed
python -m seed.load_seed
```

Toplu dosyanın API'de olmayan iki ciddiyet sinyali var: ölüm sayısı ve
**aracın çekiciyle götürülme sayısı** — "yolda bıraktı mı" sorusunun en
dolaysız ölçüsü.

> **Kişisel veri — iki ayrı katman.**
>
> **1. Yapısal alanlar hiç okunmaz.** Toplu dosya, API'nin döndürmediği
> alanlar içerir: şikayetçinin şehri, aracın VIN'inin ilk 11 hanesi, bayi
> adı ve telefonu, araç kullanıcısının adı. Hat bu alanları **hiç okumaz**
> (`tests/test_nhtsa_bulk.py::test_personal_data_is_never_read`). KVKK
> açısından "topladık ama kullanmadık" savunulabilir bir konum değildir.
>
> **2. Serbest metin maskelenir.** Şikayetin `CDESCR` alanı tüketicinin
> kendi yazdığı metindir ve NHTSA metne yazılanı filtrelemez — gerçek
> kayıtlarda telefon, VIN, bayi adresi geçer. `seed/redact.py` bunları
> ingest anında maskeler (e-posta, telefon, VIN, plaka, adres, URL, uzun
> numara) ve teknik anlatıyı bozmaz.
>
> **Dürüst sınır:** serbest metne gömülü **kişi adları** desenle
> güvenilir şekilde kaldırılamaz. "TOOK IT TO MIKE" ile "TOOK IT TO THE
> SHOP" arasındaki farkı regex ayıramaz. Bu yüzden `--mode llm` (metni
> yurt dışına gönderen tek yol) artık **açık onay ister**. Varsayılan
> `--mode template` şikayet metnini hiç kullanmaz — en güvenli yol zaten
> varsayılandır.

Eski API tabanlı hat da duruyor (yavaş ama aynı çıktıyı verir):

```bash
python -m seed.nhtsa_ingest --years 2018-2022            # dar bir aralıkla başlayın
python -m seed.nhtsa_ingest --brands Ford,Toyota,Volvo   # tek tek marka da denenebilir

# Aşama 2: grupları kronik arıza kaydına çevir. VARSAYILAN MOD ÜCRETSİZDİR --
# hiçbir API'ye istek atmaz, hiçbir kredi harcamaz.
python -m seed.nhtsa_to_seed

# Aşama 3: veritabanına yükle
python -m seed.load_seed --dry-run        # önce ne yükleneceğini gör
python -m seed.load_seed
```

**Bir seed kaydını düzelttiyseniz `--prune` kullanın.** Tekilleştirme anahtarı
motor kodunu içerir; bu doğru ama bir yan etkisi var: bir kaydın motor kodunu
ya da başlığını düzelttiğinizde yükleyici *yeni* kaydı ekler, eskisi
veritabanında kalır ve kullanıcı aynı araç için biri yanlış iki kayıt görür.
Gerçekte olan buydu — Tofaş Şahin/Doğan/Kartal kayıtlarına o araçlarda hiç
kullanılmamış motorlar (`1.6 E-torQ`, `1.4 Fire`) yazılmıştı.

```bash
python -m seed.load_seed --prune --dry-run   # ne silineceğini listele
python -m seed.load_seed --prune             # sil, sonra yükle
```

`--prune` yalnızca **editoryal** kayıtlara dokunur: tek kaynakları
`chronic_issues_seed.json` olduğu için "dosyada yok" ifadesi anlamlıdır. NHTSA
dosyası artımlı üretildiğinden aynı şey söylenemez; onu temizlemek için
`--replace-source nhtsa` var. `--only` ile birlikte kullanılamaz (tek dosya
okunursa diğer kayıtlar yanlışlıkla silinirdi).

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
> Peugeot, Citroen, Skoda, Seat ve Renault bu kaynakta **yoktur** — onlar
> için aşağıdaki MOT hattına bakın.

### 2) UK MOT — zorunlu muayene istatistikleri (ücretsiz, kayıt gerektirmez)

NHTSA'nın kapsamadığı Avrupa markalarının cevabı bu. Üstelik **beyan değil
fiili ölçüm**: DVSA'nın anonim MOT veri seti, 2005'ten beri her muayenenin
marka/model/kilometre bilgisini ve red sebebini içerir.

**Dosyalar nereden indirilir.** `open.data.dvsa.gov.uk/mot-anonymised/`
adresi bir S3 kovasıdır ve **listelemeye kapalıdır** — tarayıcıda açarsanız
`AccessDenied` alırsınız. Doğru yer data.gov.uk üzerindeki veri seti
sayfasıdır:

<https://www.data.gov.uk/dataset/c63fca52-ae4c-4b75-bab5-8b4735e1a4c9/anonymised-mot-tests-and-results>

Üç dosya gerekiyor (2023 dosya adları daha temiz; 2024'te boşluk ve parantez
var, komut satırında tırnak içine alın):

| Ne | Bağlantı |
| --- | --- |
| Sonuçlar | `dft_test_result_2023.zip` / `MOT+testing+data+results+(2024).zip` |
| Red kalemleri | `dft_test_item_2023.zip` / `MOT+Testing+data+failure+item+(2024).zip` |
| Bileşen ağacı | `lookup.zip` |

```bash
python -m seed.mot_ingest \
    --results dft_test_result_2023.zip \
    --items   dft_test_item_2023.zip \
    --lookup  lookup.zip \
    --data-year 2023 \
    --scratch /tmp/mot.sqlite        # büyük veride diski kullan; ŞART

python -m seed.load_mot --file seed/mot_stats.json --replace-year 2023
```

ZIP'leri açmanıza gerek yok, hat doğrudan okur. `lookup.zip` içinde birden
fazla tablo bulunur (`test_outcome`, `fuel_type`...); doğru olan
`dft_item_group_extract` adına göre seçilir. Arşiv düzeni değişirse hata
mesajı içindeki dosyaları listeler.

**Dosyalar `.csv` uzantılı ama virgülle ayrılmıyor** — DVSA boru işareti
(`|`) kullanıyor. Ayraç başlık satırından sezildiği için bir şey yapmanıza
gerek yok; bu not, dosyayı elle açıp "bozuk mu" diye düşünmemeniz için.

**Büyük arşivler deflate64 olabilir.** 4 GB'ı aşan içeriklerde bazı Windows
araçları bu yöntemi seçiyor ve Python'un yerleşik `zipfile` modülü onu
açamıyor (`NotImplementedError: That compression method is not supported`).
Çözüm:

```bash
pip install zipfile-deflate64
```

Paket kuruluysa import edilmesi `zipfile`ı kendiliğinden yamalıyor; hat
başka bir değişiklik gerektirmiyor. Zorunlu bağımlılık değil, yalnızca bu
veri hattını çalıştıranlar için. Alternatif: arşivi 7-Zip ile açıp içindeki
`.csv` dosyasını doğrudan verin — hat düz CSV'yi de okur.

**Süre ve `--sample`.** Sonuç dosyası 40 milyona yakın satır içerir; tam
tarama sıradan bir dizüstünde **saatler** sürer ve yarıda kesilen çalıştırma
hiçbir çıktı üretmez. Önce hızlı bir kesit almak için:

```bash
python -m seed.mot_ingest ... --sample 10   # her 10 testten biri
```

Oranlar geçerli kalır — pay ve payda birlikte küçülür — ama az örnekli
model/yaş grupları `MIN_TESTS_PER_GROUP` eşiğini geçemeyip elenir. Yani
**kapsam daralır, doğruluk daralmaz**. Uygulamayı çalışır hâlde görmek için
`--sample 10` ile başlayıp tam taramayı bilgisayar boşken çalıştırmak
pratik bir yol.

Örnekleme `test_id % N` üzerinden yapılır, "ilk N satır" değil: dosya tarihe
ya da bölgeye göre sıralı olabilir ve baş taraf filoyu temsil etmeyebilir.

**Bu hat neden kritik.** Kronik arıza kayıtlarının ~%97'si NHTSA'dan, yani
ABD pazarından geliyor. Renault, Peugeot, Citroën, Dacia, Škoda, Seat, Opel,
Cupra, DS, MG, BYD ABD'de satılmıyor — bu 15 marka için NHTSA'da **hiç kayıt
yok**. Türkiye'nin en çok sürdüğü arabalarda tek veri kaynağı bu hat.
Çalıştırılmadığı sürece Clio arayan kullanıcı boş ekran görür.

Veri raporda **ayrı bir bölüm** olarak çıkar (`inspection_stats` alanı);
kronik arıza listesine karıştırılmaz. Okuma yolu
`app/services/inspection_stat_service.py` içinde.

**MOT'un ne ölçtüğü, ne ölçmediği.** DVSA'nın resmi bileşen ağacında binek
araç için şu bölümler var: fren, süspansiyon, direksiyon, aydınlatma,
gövde/korozyon, emniyet kemerleri, egzoz/yakıt/emisyon, sürücü görüşü.
**Motor ve şanzıman bölümü yoktur** — MOT bir güvenilirlik testi değil, yol
güvenliği testidir. Bu, `app/services/inspection_stat_service.py` içinde
`MOT_UNCOVERED_CATEGORIES` olarak tanımlıdır (çalışma zamanında da gerektiği
için `seed/` değil `app/` katmanında durur; `seed/mot_config.py` buradan alır)
ve arayüz her raporda açıkça "bu veri motoru ve şanzımanı kapsamaz" yazar.
Bu hattan gelen veriyle "motor skoru" üretmek, ölçülmemiş bir şeyi ölçülmüş
gibi göstermek olurdu.

**Yayın eşikleri.** Okuma katmanı üç filtre uygular: en az 30 test
(`MIN_TEST_COUNT`), ortalamanın en az 1,15 katı (`MIN_RELATIVE_RISK`) ve
kategori başına tek satır. Ortalamanın altında kalan bir sistem "sorun"
değildir, gösterilmez; ortalamaya çok yakın bir fark ise sinyal değil
gürültüdür.

**Neden ayrı tablo (`inspection_stats`).** `ChronicIssue` anlatısal bir
iddiadır (başlık, belirti, olası neden, maliyet) ve **neden**'i açıkladığı
için kullanıcıya ne yapacağını söyler. `InspectionStat` ise bir ölçümdür
(pay, payda, oran) ve nedeni söylemez ama doğrulanabilirliği çok yüksektir.
İkisi aynı tabloya konsaydı kayıtların yarısı boş kolonlarla dolardı ve
skorlama iki farklı anlamı tek formülle işlemek zorunda kalırdı.

**Baseline zorunludur.** "%18 frenden kaldı" tek başına anlamsızdır;
ortalama %12 ise kötü, %25 ise iyidir. Bu yüzden her kayıt aynı yaş
grubunun ortalamasını da taşır ve arayüzde gösterilmesi gereken sayı mutlak
oran değil, **ortalamaya göre konumdur** (`relative_risk`). Şema bunu
`nullable=False` ile zorlar — hat "baseline'ı sonra ekleriz" diyemesin.

Yayınlama eşikleri kasıtlı olarak yüksek: bir grup için en az 30 test, bir
yaş kohortunun baseline'ı için en az 500 test. Az veriden üretilen oran,
veri görünümlü bir uydurmadır.

> **Lisans: Open Government Licence v3.0.** Ticari kullanım dahil serbest,
> **ancak atıf zorunludur.** Atıf her kaydın `source_note` alanında saklanır
> ve bu alan `nullable=False`'tur — veri dışarı aktarıldığında atfın kayıtla
> birlikte gitmesi için. Veri Birleşik Krallık pazarına aittir; TR'ye özel
> motor varyantları ve yol/yakıt koşulları farklıdır.

### 3) Marka / model / motor ağacı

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

### 4) Elle araştırma — NHTSA ve MOT'un ulaşamadığı araçlar

Togg, Chery, Hongqi ve TR'ye özel motor varyantları hiçbir yabancı açık
veri kaynağında yok. Bunlar elle araştırılıp girilir — ve elle giriş, veri
kalitesinin en kolay bozulduğu yerdir. Bu yüzden format **zorlayıcıdır**:

```bash
# seed/manual/*.json dosyalarına kayıt yazın (biçim: seed/manual/_ORNEK.json)
python -m seed.load_manual --dry-run    # önce doğrula
python -m seed.load_manual
```

Doğrulamayı geçemeyen kayıt **yüklenmez** ve script sıfır dışı kodla biter
(CI'a bağlanabilir). Kuralı hatırlamak zorunda kalmak, er ya da geç unutmak
demektir.

**Telif: olgu ≠ ifade.** Telif hakkı olguları korumaz, **anlatımı** korur.
Bir makaleyi okuyup olguyu kendi cümlelerinizle yazmak serbesttir; cümleleri
kopyalamak — ya da bir LLM'e yeniden yazdırmak — ihlaldir (işlenme eser).

**Daha sinsi olan: tek kaynaktan sistematik çekme.** Tek tek olgular serbest
olsa bile bir veritabanının önemli kısmını almak **ayrıca** ihlaldir
(FSEK Ek m.8 — veritabanı yapımcısının hakkı). Doğrulayıcı bunu
hatırlamaya değil kurala bağlar: **her kayıt en az iki bağımsız kaynak
ister** (ya da tek bir resmi kaynak).

**Güven seviyesi kanıtı aşamaz.** `high` demek için resmi (yargı/bilirkişi)
ya da üretici kaynağı şarttır. Beş forum gönderisi `high` yapmaz — sayı,
kaliteyi ikame etmez. Bu yalnızca dürüstlük değil sorumluluk meselesi:
"X modelde Y arızası var" bir şirketin ürünü hakkında olgusal iddiadır ve
yanlışsa iddia bizimdir.

**En güvenli kaynak: yargı kararları.** Türkiye'de mevzuat ve yargı
kararları **FSEK m.31 uyarınca telif korumasının dışındadır** —
`karararama.yargitay.gov.tr` üzerinden herkese açık. Ayıplı mal davaları
belirli marka/model/motor için açılır, arıza bilirkişi raporuyla teknik
olarak tespit edilir ve dosya numarasıyla doğrulanabilir. Yani hem telif
açısından en güvenli hem kanıt olarak en güçlü kaynak; `confidence: high`
hak eden nadir kaynaklardan. Sınırı: dava açılacak kadar ciddi arızaları
görürsünüz, küçük kronik sorunları göremezsiniz.

> **Otomatik kazıma yapılmaz.** Ne Yargıtay sistemine ne YouTube'a
> otomatik istek atılır. YouTube transkriptlerini toplu çekmek ayrıca
> kullanım şartları ihlalidir (telifden ayrı bir başlık) ve Türkçe otomatik
> transkriptler teknik terimleri bozduğu için LLM'e verildiğinde
> **kendinden emin saçmalık** üretir — projenin "her cümlenin arkasında
> izlenebilir bir kayıt var" iddiasının tam tersi. Video ve makale
> **ipucudur**; kaydı insan yazar, kaynak künyesi `source_note`'a girer.

### 5) Kullanıcı bildirimleri (crowdsource)

Bu, **Togg, Chery ve Hongqi için tek kaynaktır** — hiçbir yabancı açık veri
kaynağında yoklar. Aynı şekilde TR'ye özel motor varyantları, yakıt kalitesi
ve yol koşullarından kaynaklanan arızalar da yalnızca buradan gelir.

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

## Doğrulama

- Backend: `pytest` gerçek Postgres + pgvector'e karşı koşar (CI'da geçici bir
  `pgvector/pgvector:pg16` container'ı). Yeni bir koruma yazıldığında koruma
  bozulup testin kırmızıya döndüğü doğrulanır (mutasyon testi); boş kümede
  gezip yeşil kalan test, olmayan testten beterdir.
- Web: `npx tsc --noEmit`, `npm run lint`, `npm run build`.
- Mobil: `flutter analyze`, `flutter test`.

Hepsi `.github/workflows/ci.yml` içinde her push ve PR'da çalışır.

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
docker compose exec db psql -U otorika -c "CREATE DATABASE otorika_test;"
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
2. **New Project → Deploy from GitHub repo** ile `otorika` reponuzu seçin.
   Railway kök dizindeki `Dockerfile`'ı otomatik algılar (`railway.toml` ile
   build/healthcheck ayarları da hazır).
3. Postgres için Railway'in **managed Postgres eklentisi pgvector
   içermez** — bunun yerine docker-compose'daki gibi ayrı bir servis olarak
   `pgvector/pgvector:pg16` Docker image'ını ekleyin: **New → Docker Image**
   → `pgvector/pgvector:pg16`, ortam değişkenleri `POSTGRES_USER=otorika`,
   `POSTGRES_PASSWORD=<güçlü bir şifre>`, `POSTGRES_DB=otorika`.
4. API servisinin ortam değişkenlerini girin:
   - `DATABASE_URL` → `postgresql+psycopg://otorika:<şifre>@<db-servis-adı>.railway.internal:5432/otorika`
     (Railway'in private network adresi; db servisinin Railway panelinde
     gösterilen adını kullanın)
   - `LLM_ENABLED=false` (varsayılan; LLM anahtarı gerekmez)
   - `JWT_SECRET` → **mutlaka** rastgele/güçlü bir değerle değiştirin,
     varsayılan `CHANGE_ME_IN_PRODUCTION` üretimde güvensizdir
   - `ENVIRONMENT=production`
   - `CORS_ORIGINS` → aşağıda Vercel adımından sonra frontend URL'iniz
     belli olunca bunu girin (ör. `https://otorika.vercel.app`)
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
4. Deploy edin. Vercel size bir URL verecek (ör. `https://otorika.vercel.app`).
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

Kod MIT lisanslıdır (`LICENSE`). Veri, bağımlılık, font ve görsel
varlıkların tam lisans dökümü: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
**Otorika adı ve logosu** MIT kapsamında değildir; çatallar kendi ad ve
logolarını kullanmalıdır. Kronik arıza seed verisi kamuya açık
kaynaklardan derlenmiştir; hiçbir üçüncü taraf sitenin metni
kopyalanmamıştır. Otorika bir ön bilgilendirme aracıdır, ekspertizin ya da
yetkili servisin yerini tutmaz.

### Kullanılan kaynakların lisansları

| Kaynak | Lisans | Şart |
|---|---|---|
| NHTSA şikayet verisi | ABD kamu malı (`us-pd`) | Yok |
| DVSA MOT anonim verisi | Open Government Licence v3.0 | **Atıf zorunlu** (kayıtta saklanır) |
| Kullanıcı bildirimleri | Kendi verimiz | Moderasyondan geçer |
| Arıza kodu sözlüğü | Otorika'nın kendi Türkçe metni (MIT) | SAE J2012 metni kopyalanmadı; yalnızca kodların anlamı (olgu) |
| Fontlar (Nunito, IBM Plex Mono) | SIL Open Font License | Yok |

### Bilerek kullanılmayan kaynaklar

Veritabanını hızlı büyütmenin cazip ama yasal olmayan yolları var; bunlar
bilinçli olarak dışarıda bırakıldı:

- **Kronik arıza sitelerini kazımak.** İçerik telifli olduğu gibi,
  derlemenin kendisi de veritabanı olarak korunur (TR: FSEK; AB: sui
  generis veritabanı hakkı). Metni bir LLM'e yeniden yazdırmak bunu
  aklamaz — işlenme eser sayılır.
- **TÜV Report / ADAC Pannenstatistik.** Lisanslı ticari ürünler.
- **Forum gönderileri.** Telif dışında, KVKK kapsamında kişisel veri de
  içerirler.
- **Üretici teknik servis bültenleri (TSB).** Telifli.

Toplanan açık verilerdeki kişisel alanlar (VIN, şehir, bayi bilgisi,
kullanıcı adı) hatlarda **hiç okunmaz**; bu bir testle güvence altındadır.
