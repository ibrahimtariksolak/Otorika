# Otorika — devam notu

> Bu dosya uzun bir çalışma oturumunun devrini sağlamak için yazıldı.
> Yeni sohbete başlarken bunu okutun.
> Son güncelleme: MOT hattı filtre düzeltmeleri + değerleme modülü kaldırıldı

---

## 1. Hemen yapılacaklar (sırayla)

Her yeni PowerShell'de önce: `cd D:\OTORIKA` ve `.\.venv\Scripts\activate`

`main` = `origin/main`, push bekleyen bir şey yok. `yedek.sql` alınmış
durumda (repo kökünde, artık `.gitignore`'da).

```powershell
# 1) Şema kayması — alembic damgası şemadan ileride
python -m scripts.check_schema        # ölçer, komutları yazar
alembic stamp 0005
alembic upgrade head                  # 0009 dahil — bkz. aşağıdaki not
python -m scripts.check_schema        # doğrula

# 2) Model normalizasyonunu veritabanına işle
python -m seed.load_seed --replace-source nhtsa

# 3) MOT verisi (Türkiye pazarı markaları için tek kaynak)
python -m seed.mot_ingest --results dft_test_result_2023.zip `
    --items dft_test_item_2023.zip --lookup lookup.zip `
    --data-year 2023 --scratch D:\mot.sqlite --sample 10
python -m seed.load_mot --file seed/mot_stats.json --replace-year 2023
```

**0009 iki tablo düşürüyor** (`listings`, `valuation_reports` — bkz. §5).
`alembic upgrade head` demeden önce boş olduklarını doğrulayın; bir
dakikalık iş, geri dönüşü olmayan adım:

```powershell
docker compose exec db psql -U otorika -d otorika -c `
  "SELECT (SELECT COUNT(*) FROM listings) AS listings,
          (SELECT COUNT(*) FROM valuation_reports) AS reports;"
```

İkisi de 0 ise devam edin. Değilse `alembic upgrade 0008`'de durup haber
verin: migration'ın `downgrade`'i şemayı geri getirir ama **veriyi
getirmez**.

`--sample 10` ~15–20 dk sürer. Tam tarama saatler alır ve yarıda kesilirse
hiçbir çıktı üretmez.

> **Hat ilk çalıştırmada BOŞ çıktı verdi — sebebi bulundu, düzeltildi
> (`a8c3e4d`), ikinci çalıştırma Antigravity terminalinde başlatıldı.**
> İlk denemede 3.067.557 muayene yüklendi, sonra `0 red sebebi alındı` ve
> `0 istatistik kaydı üretildi` yazıp sessizce başarıyla çıkmıştı.
>
> Kök neden: `test_item.rfr_id` ile `item_group.test_item_id` **ayrı
> kimlik uzayları** (0–25.129'a karşı 10.001–40.683, kesişim **sıfır**).
> Köprü `lookup.zip` içindeki `item_detail.csv`'ydi ve kod onu hiç
> açmıyordu. Artık zincir doğru: `rfr_id → item_detail → test_item_id →
> item_group ağacı → kategori`. Gerçek veriyle doğrulandı: 4.775 `rfr_id`
> kategoriye bağlandı, gerçek red kalemlerinin %37,7'si eşleşiyor.
>
> Sınıf ve sonuç filtreleri ise **çalıştı**: 2.046.133 binek dışı araç ve
> 198.493 tamamlanmamış muayene ayıklandı.
>
> Sessiz başarısızlık artık yapısal olarak imkânsız: sıfır eşleşme
> `SystemExit` veriyor. Boş bir `mot_stats.json`, "bu araçlarda sorun yok"
> diye okunabilecek bir dosyadır.
>
> **2026-08-10, Antigravity oturumu:** ortam doğrulaması (Python 3.11.5,
> FastAPI 0.139.0) ve şema kontrolü (damga 0009, eksiksiz) geçti, NHTSA
> seed yüklendi (8.831 + 285 kayıt). `mot_ingest --sample 10` çalıştırıldı;
> önceki gibi 0 kayıt üretmedi — filtre/köprü düzeltmesi devrede. `seed/
> mot_stats.json` diskte kalıcı olarak üretildi (5,88 MB, 171.115 satır)
> ama **yükleme adımı bu oturumda hiç çalıştırılmadı** — tablo boş kaldı.
>
> **Aynı gün, Claude Code oturumu:** `inspection_stats` tablosu `SELECT
> COUNT(*)` ile 0 olarak doğrulandı, ardından `python -m seed.load_mot
> --file seed/mot_stats.json --replace-year 2023` çalıştırıldı: **9.006
> yeni kayıt, 0 güncelleme.** DB'de doğrulandı — 9.006 satır, 36 marka,
> 750 model (`source_type='uk_mot' AND data_year=2023`). MOT hattı artık
> uçtan uca çalışıyor ve rapora bağlı veri gerçekten dolu.

---

## 2. Proje durumu

| | |
|---|---|
| Yığın | FastAPI + PostgreSQL/pgvector · Next.js 16 · Flutter |
| Test | 463 geçiyor |
| Lint | ruff temiz · tsc temiz · `flutter analyze` temiz |
| Kronik arıza kaydı | ~8.831 (NHTSA) + 285 (editoryal) |
| Seçim ağacı | 35 marka, 461 model |

**Ortam:** `VOYAGE_API_KEY` ve `ANTHROPIC_API_KEY` boş. Semantik arama kapalı
(sekmeler kaldırıldı), AI teşhisi çalışmıyor ama çökmüyor.

**Geliştirmede ücretsiz LLM (Gemini).** Teşhis akışını para harcamadan
çalışır hâlde denemek için LiteLLM proxy'si Gemini'ye yönlendirilebilir —
backend'de sıfır kod değişikliği, çünkü `diagnosis_service` zaten
`ANTHROPIC_BASE_URL` doluysa oraya konuşuyor:

```powershell
# Kurulum (bir kez) -- ortam REPONUN DISINDA olmali, sebebi asagida
python -m venv D:\litellm-venv
D:\litellm-venv\Scripts\python.exe -m pip install "litellm[proxy]" "fastapi==0.140.6"

# Her calistirmada
$env:GEMINI_API_KEY = "..."                     # aistudio.google.com
D:\litellm-venv\Scripts\litellm.exe `
    --config D:\OTORIKA\litellm_config.yaml --port 4000

# .env: ANTHROPIC_BASE_URL=http://localhost:4000
#       ANTHROPIC_MODEL=gemini-flash
#       ANTHROPIC_API_KEY=sk-anything
# Sonra backend'i YENIDEN BASLATIN -- get_settings() lru_cache'li.
```

İki tuzak, ikisi de vakit kaybettirdi:

**`fastapi==0.140.6` şart.** litellm 1.96 `fastapi>=0.136.3,<1.0` diyor ama
kullandığı `get_flat_dependant` 0.140.7'de kaldırılmış; üst sınır fazla
gevşek olduğu için pip en yenisini kurup proxy'yi import hatasıyla hiç
açtırmıyor.

**Sanal ortam repo dışında olmalı.** litellm `load_dotenv()` çağırıyor ve
`python-dotenv`'in `find_dotenv`'i varsayılan olarak *çalışılan klasörden
değil, çağıran modülün dosya konumundan* yukarı yürüyor. Ortam repo
içindeyse yol `site-packages → Lib → .venv-litellm → D:\OTORIKA` diye ilerleyip
bizim `.env`'imizi buluyor ve uygulamanın `DATABASE_URL`'i proxy'ye sızıyor:
`DATABASE_URL uses unsupported scheme 'postgresql+psycopg'`. Bu yüzden
`cd $env:TEMP` gibi çözümler **işe yaramaz** — arama CWD'ye bakmıyor. Yan
fayda: proxy veritabanı bilgilerimizi hiç görmüyor.

Ollama'ya göre avantajı function-calling'i sağlam desteklemesi; kod forced
`tool_choice` kullanıyor ve `_parse_fallback_text` tam da DeepSeek-R1 bunu
her zaman onurlandırmadığı için yazılmıştı.

> **Ücretsiz katman üretimde kullanılamaz.** Gönderilen istemler modeli
> geliştirmek için kullanılır ve insan değerlendiriciler inceleyebilir.
> LLM'e giden istem `user_description` içeriyor — serbest metin, yani
> servis adı, semt, plaka, telefon. NHTSA metinlerinde PII maskeleniyor
> (`seed/redact.py`) ama kullanıcının canlı girdisi maskelenmiyor. KVKK
> açısından iki ayrı mesele: yurt dışına aktarım (m.9) ve sağlayıcının
> veriyi kendi amacıyla işlemesi.
>
> Bu yüzden `ENVIRONMENT=production` iken dolu bir `ANTHROPIC_BASE_URL`
> ile uygulama **açılmıyor** (`app/core/config.py`,
> `_refuse_untrusted_llm_in_production`). Kaçış yolu var ama bir hata
> değil bir **beyan**: `LLM_ALLOW_UNTRUSTED_PROVIDER=true`. Yayına
> çıkarken ücretli katmana geçilecek — orada istemler eğitimde
> kullanılmaz. Hukuki tarafı bir hukukçuya doğrulatın.

---

## 3. Bu oturumda çözülen kritik hatalar

Hepsi testli ve mutasyonla sınandı.

**Motor filtresi kayıtların %94'ünü gizliyordu.** Arama ekranı katı
`ILIKE` yapıyordu; NHTSA kayıtlarının %78'inde motor kodu yok (arıza modelin
tamamını ilgilendiriyor). Rapor akışı zaten `VEYA motor boş` kullanıyordu —
iki ekran aynı soruya farklı cevap veriyordu. Corolla 1 → 62 kayıt.

**Seçim ağacı 551 modelin 121'ini gösteriyordu.** Ağaç yalnızca editoryal
seed'den üretiliyordu. Artık model/yıl tüm kaynaklardan, motor yalnızca
editoryaldan geliyor.

**Donanım kodu model sanılıyordu.** BMW 3 Serisi ağaçta 14 ayrı girişti
(`320I`, `328D`, `330E`…). BMW 84→32, Mercedes 64→26 modele indi. M ve AMG
modelleri (M2, M240i, E43, GL63) kullanıcı kararıyla **ayrı** tutuluyor.
BMW motosikletleri atıldı.

**Büyük `test_id`'lerde float yuvarlaması.** `int(float(x))` 2^53 üstünü
bozuyordu. Düzeltme doğru ve ucuz bir sigorta, ama gerekçesi ölçümle
doğrulanmadı — bkz. §3b.

**Muayene verisinin okuma yolu hiç yoktu.** `inspection_stats` tablosu,
migration'ı ve veri hattı vardı ama hiçbir kod okumuyordu. Rapora bağlandı.

**Eksik migration tüm raporu düşürüyordu.** Artık yalnızca "tablo yok"
hatası yakalanıp günlüğe yazılıyor; rapor çalışmaya devam ediyor.

---

## 3b. MOT hattı: üç filtre hatası (ham veriyle doğrulandı)

Hepsi testli ve mutasyonla sınandı. Ölçümler `dft_test_result_2023.zip`
dosyasının ilk 3 milyon satırından.

**Motosiklet ve kamyonet muayeneleri otomobil havuzuna karışıyordu.**
DVSA `test_class_id` alanı **hiç filtrelenmiyordu**. Ölçülen kirlilik:
Honda %9,4 · Suzuki %7,9 · BMW %1,6 motosiklet (sınıf 1/2); genelde %3,1
yük aracı (sınıf 7). Hata iki katmanlıydı — motosikletler baseline'ın
**paydasına** da girdiği için yalnızca o markaların değil **tüm**
karşılaştırmaların ölçeğini kaydırıyordu. Artık yalnızca sınıf 4 (binek).

**Terk edilen muayeneler paydayı şişiriyordu.** `test_result` sütunu
`_require` listesindeydi ama **hiç okunmuyordu** — kaybolmuş bir filtrenin
klasik izi. ABA/ABR/ABRVE/R kodları muayenenin *yapılmadığı* kayıtlardır
(ölçülen: %0,58) ve paydaya girince arıza oranı olduğundan **düşük**
çıkıyordu. PRS (istasyonda onarılıp geçen) bilinçli olarak sayılıyor:
araç gerçekten kalmış, red kalemleri `test_item`'da duruyor.

**`--sample` ikinci geçişe uygulanmıyordu.** `fails` tablosuna dosyadaki
her eşleşen kalem yazılıyordu — markası tutmayan, yaşı dışarıda kalan,
örneklemede elenen testlerinki dahil. Sonuç doğruydu (`build_stats` zaten
INNER JOIN yapıyor) ama `--sample 10` yalnızca ilk geçişi hızlandırıyor,
ikinci geçiş yine 1,98 GB'lik `test_item` dosyasının tamamını SQLite'a
yazıp üzerine indeks kuruyordu. Artık `tests`'te karşılığı olmayan kalem
hiç yazılmıyor.

### Notlardaki iki kök neden düzeltmesi

**`test_id % N == 0` neden SIFIR seçmişti:** float yuvarlaması yüzünden
değil — **DVSA test_id değerlerinin tamamı tek sayı.** 800 bin satırlık
ölçümde `test_id % 10` dağılımı yalnızca {1, 3, 5, 7, 9}, her biri ~%20.
Çift sayı hiç yok, dolayısıyla `% 10 == 0` hiçbir zaman tutmuyor.

**2^53 eşiği bu veri setinde aşılmıyor:** ölçülen `test_id` aralığı
755 – 1.999.996.901 (≈2×10⁹), 2^53'ün (≈9×10¹⁵) yedi kat mertebe altında.
Yani float yuvarlaması bu veride **hiç tetiklenmemişti**; `_int`
düzeltmesi gelecek yıllara karşı sigortadır, düzelttiği somut bir sayı
kayması değil. Notlarda "en tehlikeli hata" diye kayıtlıydı; asıl
tehlikeli olan yukarıdaki sınıf filtresiydi.

---

## 4. Kalıcı ilkeler (bunlara uyuldu, uyulmaya devam etmeli)

- **Puan verilmiyor.** Şikayet sayısı bir kesirin yalnızca payı; payda
  (kaç araç yolda) bilinmeden skor güvenilirliği değil **satış hacmini**
  ölçüyordu. Toyota Corolla 63 kayıtla "DİKKATLİ OLUN" çıkıyordu.
- **Ölçülmemiş şey ölçülmüş gibi sunulmaz.** MOT motora ve şanzımana
  bakmaz; her raporda bu açıkça yazıyor.
- **Baseline'sız oran yayınlanmaz.** "%18 fren arızası" tek başına anlamsız.
- **"Veri yok" ≠ "sorun yok".** `NoDataNotice` bileşeni tek noktada.
- **KVKK:** NHTSA kamu malı, MOT OGL v3.0 (atıf kayıtta saklanıyor),
  şikayet metinlerinde PII maskeleniyor. Kullanıcı sınırı: *"asla KVKK ve
  yasal sınırlar dışına çıkamayız."*
- **Olgular telif kapsamında değil.** Bilinen bir arızayı kendi cümlenizle
  yazmak serbest; başkasının metnini/veritabanını kopyalamak değil.

---

## 5. Açık işler

**Veri derinliği — asıl mesele.** Kronik arıza kayıtlarının ~%97'si
NHTSA'dan, yani ABD pazarından. Renault, Peugeot, Citroën, Dacia, Škoda,
Seat, Opel ABD'de satılmıyor → Türkiye'nin en çok sürdüğü arabalarda
neredeyse hiç kayıt yok (Clio 2, Octavia 3, Egea 4). MOT hattı bu boşluğu
kısmen kapatacak; kalıcı çözüm **editoryal içerik** (en çok satan ~30 araç
için kendi araştırmanızla yazılmış ~120 kayıt). `seed/manual_records.py`
zorlayıcı giriş formatı hazır.

**Değerleme modülü kaldırıldı (karar verildi).** "Yarım kalmış özellik"
sanılıyordu; incelemede daha kötüsü çıktı — router `main.py`'de
**kayıtlıydı**, yani uçlar canlıydı:

- Her iki uç da kimlik doğrulaması istemiyordu (diğer tüm yazma uçları
  `get_current_user` kullanırken bunlar yalnızca `get_db` alıyordu).
- `predict_price`, `brand` ve `model` parametrelerini alıp **hiç
  kullanmıyordu**: her araca 1.000.000 TL taban. Clio ile S-Serisi aynı
  fiyatı alıp bu sayı `predicted_price_try` olarak dışarı veriliyordu.
- `risk_score` §4'teki "puan verilmiyor" ilkesinin ihlaliydi ve 0008'de
  düzeltilen hatanın aynısıydı: skor kronik arıza **kayıt sayısından**
  üretiliyordu. Clio (0 NHTSA kaydı) → `risk_score = 0`, yani "temiz";
  Corolla → yüksek risk. Tam tersi.

`DiagnosisRequest` `app/models/diagnosis.py`'ye taşındı (tabloya
dokunulmadı). Migration `0009` iki tabloyu düşürüyor, `downgrade` şemayı
geri getiriyor.

**Arayüz kaldırılan özelliği tanıtmaya devam ediyordu.** Backend silindi
ama web sitesinin ana sayfasında "İkinci el değerleme — ilan fiyatının
piyasa tahminine göre sapmasını gör" kartı duruyordu ve `/register`'a
yönlendiriyordu. Yani kullanıcı, kaydolduktan sonra bulamayacağı bir şey
için kaydoluyordu. Kart kaldırıldı.

Aynı taramada **daha sinsi bir tanesi** çıktı: hem web hem mobil, satın
alma öncesi raporu "sistem bazlı **risk skoru**" diye tanıtıyordu — oysa
skor `0008` ile bilinçli olarak kaldırılmıştı (§4). Dört yerde düzeltildi:
`frontend/src/app/page.tsx` (2), `mobile/.../home_screen.dart`,
`mobile/.../onboarding_screen.dart`. Metinler artık raporun gerçekten
verdiğini söylüyor: sistemlere ayrılmış kayıtlar, kaçının o motora ait
olduğu, satıcı soruları, kontrol listesi.

> Sağlık pasaportundaki skor (`passport.score`, Modül C) **meşru** ve
> duruyor: kullanıcının kendi bakım kayıtlarına dayanıyor, yani paydası
> var. Kaldırılan skor, kaç aracın yolda olduğu bilinmeden şikayet
> sayısından üretilendi.

Modül B'ye dönülürse: "piyasa tahmini" gerçek ilan verisi ister ve o veri
üçüncü taraf ilan sitelerinden gelir — hem teknik hem **hukuki** bir
mesele (kullanıcı sınırı: *"asla KVKK ve yasal sınırlar dışına
çıkamayız"*). Sıfırdan ve önce hukuki zeminle ele alınmalı.

Aynı hatanın başka bir modülde tekrarlanmaması için
`tests/test_app_imports.py` içine **toplu bir koruma** eklendi: durum
değiştiren her uç ya `get_current_user` istemeli ya da
`PUBLIC_WRITE_ROUTES` listesinde açıkça yer almalı (şu an yalnızca
`register` ve `login`).

**Yayına alma:** Clio arayan kullanıcı boş ekran görmeden yayınlamamak
üzerinde anlaşıldı. Ödeme altyapısı ve embedding sağlayıcısı bilinçli
olarak ertelendi.

---

## 6. Ortam tuzakları (tekrar tekrar vakit kaybettirdi)

- Yeni PowerShell'de **`.venv` aktif değilse** `alembic`/`python -m seed.*`
  çalışmaz.
- DVSA dosyaları `.csv` uzantılı ama **boru işaretiyle (`|`)** ayrılıyor;
  büyük arşivler **deflate64** (→ `pip install zipfile-deflate64`).
- `open.data.dvsa.gov.uk/mot-anonymised/` **listelemeye kapalı**; doğru yer
  [data.gov.uk veri seti sayfası](https://www.data.gov.uk/dataset/c63fca52-ae4c-4b75-bab5-8b4735e1a4c9/anonymised-mot-tests-and-results).
- Ham DVSA dosyaları ve `mot.sqlite` `.gitignore`'da; repo köküne
  taşınırlarsa `git add -A` 1,5 GB'ı stage'lemeye çalışır. `yedek.sql`
  (pg_dump çıktısı, 124 MB) aynı tuzağa düşüyordu — o da eklendi.
- 2023 arşivlerinden **yalnızca `test_result.csv` deflate64**;
  `test_item.csv` düz deflate. Yani hata ilk dosyada çıkar, ikincisinde
  çıkmaz — "bir tanesi açıldı, sorun yok" diye düşünmeyin.
- `lookup.zip` içindeki `mdr_test_outcome.csv` ve `mdr_test_type.csv`
  küçük dosyalar ve kod tablolarının **resmî listesi**. Filtre yazmadan
  önce bunlara bakın; sınıf/sonuç hataları tam da bakılmadığı için oluştu.

**Ortam ayrışımı — FastAPI çözüldü, Python açık kaldı:**

| | Python | FastAPI |
|---|---|---|
| Yerel `.venv` | **3.11** | 0.139.0 |
| CI (`.github/workflows/ci.yml`) | 3.12 | 0.139.0 |
| Üretim (Dockerfile → Railway) | 3.12 | 0.139.0 |

FastAPI pin'i uzun süre `0.115.6`'daydı ama yerel ortamda `0.139.0`
kuruluydu; yani **geliştirme ve test, CI ile üretimin yayınladığı
sürümden farklı bir FastAPI'de yapılıyordu.** Somut bir hataya yol açtı:
0.139 `include_router`'ın rota yapısını değiştirdi, rota tarayan güvenlik
testi sessizce boş kümede gezmeye başladı — yerelde kırmızı, CI'da yeşil
olurdu. Pin fiilen geliştirilen sürüme hizalandı.

Kalan iş: yerel Python 3.11, CI ve üretim 3.12 (`ruff.toml` da
`target-version = "py312"`). Aradaki fark bugüne kadar bir soruna yol
açmadı ama aynı sınıf hatanın ikinci ekseni. `.venv`'i 3.12 ile yeniden
kurmak temizler:

```powershell
deactivate
Remove-Item -Recurse -Force .venv
Get-ChildItem -Path . -Include __pycache__ -Recurse -Directory -Force |
  Where-Object { $_.FullName -notmatch '\\\.venv\\' } | Remove-Item -Recurse -Force

py -3.12 -m venv .venv
.\.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install zipfile-deflate64        # yalnızca MOT hattı için, bkz. aşağıdaki not

python -c "import sys, fastapi; print(sys.version); print('fastapi', fastapi.__version__)"
ruff check .
pytest -q                            # 463 beklenir
```

Beklenen: Python 3.12.x · fastapi 0.139.0 · 463 test.
`requirements.txt`'teki tüm paketlerin Windows + Python 3.12 wheel'i var,
yani derleyici gerekmiyor (ölçüldü).

> **`zipfile-deflate64` `requirements.txt`'te DEĞİL** — uygulamanın
> çalışması için gerekli olmadığından bilinçli olarak dışarıda. Ama
> `.venv` her yeniden kurulduğunda kaybolur ve MOT hattı yine deflate64
> hatasıyla durur. Yukarıdaki satır bunu kapatır.
