# OtoIQ — devam notu

> Bu dosya uzun bir çalışma oturumunun devrini sağlamak için yazıldı.
> Yeni sohbete başlarken bunu okutun.
> Son güncelleme: commit `b33bc85`

---

## 1. Hemen yapılacaklar (sırayla)

Her yeni PowerShell'de önce: `cd D:\OTOIQ` ve `.\.venv\Scripts\activate`

```powershell
git push origin main          # 2 commit bekliyor

# 1) Şema kayması — alembic damgası şemadan ileride
python -m scripts.check_schema        # ölçer, komutları yazar
docker compose exec db pg_dump -U otoiq otoiq > yedek.sql
alembic stamp 0005
alembic upgrade head
python -m scripts.check_schema        # doğrula

# 2) Model normalizasyonunu veritabanına işle
python -m seed.load_seed --replace-source nhtsa

# 3) MOT verisi (Türkiye pazarı markaları için tek kaynak)
python -m seed.mot_ingest --results dft_test_result_2023.zip `
    --items dft_test_item_2023.zip --lookup lookup.zip `
    --data-year 2023 --scratch D:\mot.sqlite --sample 10
python -m seed.load_mot --file seed/mot_stats.json --replace-year 2023
```

`--sample 10` ~15–20 dk sürer. Tam tarama saatler alır ve yarıda kesilirse
hiçbir çıktı üretmez.

---

## 2. Proje durumu

| | |
|---|---|
| Yığın | FastAPI + PostgreSQL/pgvector · Next.js 16 · Flutter |
| Test | 451 geçiyor |
| Lint | ruff temiz · tsc temiz · `flutter analyze` temiz |
| Kronik arıza kaydı | ~8.831 (NHTSA) + 285 (editoryal) |
| Seçim ağacı | 35 marka, 461 model |

**Ortam:** `VOYAGE_API_KEY` ve `ANTHROPIC_API_KEY` boş. Semantik arama kapalı
(sekmeler kaldırıldı), AI teşhisi çalışmıyor ama çökmüyor.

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
bozuyordu → farklı testler aynı id'ye düşüp `INSERT OR IGNORE` ile eleniyordu
→ payda küçülür, **arıza oranı olduğundan yüksek çıkardı.** En tehlikeli
hataydı; sessizce makul görünen yanlış istatistik üretecekti.

**Muayene verisinin okuma yolu hiç yoktu.** `inspection_stats` tablosu,
migration'ı ve veri hattı vardı ama hiçbir kod okumuyordu. Rapora bağlandı.

**Eksik migration tüm raporu düşürüyordu.** Artık yalnızca "tablo yok"
hatası yakalanıp günlüğe yazılıyor; rapor çalışmaya devam ediyor.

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

**Karar bekleyen:** `valuation` modülü (API + model + servis + şema)
hiçbir arayüze bağlı değil — yarım kalmış özellik. Silmek tablo düşüren
migration gerektirir. `DiagnosisRequest` modeli de o dosyada yaşıyor ve
her yerde kullanılıyor, dolayısıyla dosya tümüyle silinemez.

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
  taşınırlarsa `git add -A` 1,5 GB'ı stage'lemeye çalışır.
