# Otorika'ya katkı

Teşekkürler. Otorika'nın en büyük eksiği kod değil, **veri**: Türkiye'de
yaygın modellerde (Clio, Egea, Megane, Corsa, i20…) kronik arıza kaydı az.
En değerli katkı, kaynaklı bir editoryal kayıt ya da bir Türkçe arıza kodu
açıklamasıdır.

Katkı vermeden önce README'deki [Duruşumuz](README.md#duruşumuz) bölümünü
okuyun. Bu kurallara aykırı bir değişiklik (ör. bir "güvenilirlik puanı")
kabul edilmez.

## 1. Editoryal kronik arıza kaydı

Kayıtlar `seed/manual/*.json` dosyalarına girilir. Biçim
`seed/manual/_ORNEK.json` dosyasında, kurallar `seed/manual_records.py`
başlığında anlatılıyor. Özetle:

- **En az iki bağımsız kaynak**, ya da tek bir resmî kaynak (üretici
  duyurusu, resmî geri çağırma). `sources` alanına kaynağın *ne olduğu*
  yazılır, *ne dediği* değil.
- **Metin kopyalanmaz.** Kaynağı okuyun, olguyu öğrenin, kendi
  cümlelerinizle yazın. Telif olguyu değil anlatımı korur.
- **LLM'e yazdırılmaz.** Bir metni dil modeline yeniden yazdırmak telif
  açısından aklamaz ve uydurma olgu riski taşır.
- **Güven seviyesi kanıtla tutarlı olmalı.** İki forum gönderisi `high`
  olamaz; doğrulayıcı bunu yükleme engeli olarak uygular.
- **Maliyet girmeyin.** Otorika onarım masrafı göstermez; iddiası kronik
  arıza bilgisidir. TL fiyatları birkaç ayda eskir ve kaynaklı bir aralık
  bulmak neredeyse imkânsızdır. `estimated_cost_*` alanlarını `null`
  bırakın; API bu alanları zaten vermiyor.
- **Bilmediğiniz alanı boş bırakın.** Tahmini bilgi uydurmayın.

Hangi araçtan başlayacağınızı ölçülmüş öncelik listesi söyler:

```bash
python -m scripts.coverage_gaps
```

Göndermeden önce doğrulayın:

```bash
python -m seed.load_manual --dry-run
```

## 2. Arıza kodu (DTC) sözlüğü

Sözlük `app/services/dtc_dictionary.py` içinde.

- **Yalnızca jenerik kodlar** girer: P0xxx, P2xxx, U0xxx (ve B0/C0).
  Üreticiye özel kodlar (P1xxx, C1xxx, U1xxx…) markadan markaya farklı anlam
  taşır; tek bir anlamla sözlüğe girmez. Test bunu engeller.
- Metin sizin Türkçe ifadeniz olmalı. SAE J2012'nin İngilizce başlıklarını
  ya da başka bir sitenin açıklamalarını kopyalamayın.
- Aciliyet: `high` = sürüşe devam etmek hasarı büyütebilir ya da güvenliği
  etkiler; `medium` = yakın zamanda bakılmalı; `low` = acil değil.

```bash
pytest -q tests/test_dtc.py
```

## 3. Kod katkısı

### Geliştirme ortamı

Kurulum README'de. Kısaca: `docker compose up -d db api`, sonra web için
`cd frontend && npm run dev`, mobil için `cd mobile && flutter run`.

### Göndermeden önce

```bash
ruff check .
pytest -q                                   # Postgres gerekir
cd frontend && npx tsc --noEmit && npm run lint && npm run build
cd mobile && flutter analyze && flutter test
```

CI aynı adımları çalıştırır.

### Kurallar

- **Testler mutasyonla sınanır.** Yeni bir koruma yazdıysanız korumayı bozun
  ve testin kırmızıya döndüğünü görün. Boş kümede gezip yeşil kalan test,
  olmayan testten beterdir.
- **Yorumlar NEDEN'i anlatır.** Ne yapıldığını kod zaten söylüyor; hangi
  hatanın yaşandığını ve neyin denendiğini yazın.
- **Sessiz başarısızlık yok.** Boş çıktı üretip başarıyla çıkmak yerine hata
  verin, sebebi ve çözümü yazın.
- **Tasarım:** gradyan, parlama ve süs animasyonu eklemeyin. Renkler ve
  kurallar `frontend/src/app/globals.css` ile
  `mobile/lib/core/theme/app_theme.dart` dosyalarının başında.
- **KVKK:** Kullanıcı metinlerinde kişisel veri maskelenir
  (`seed/redact.py`). Toplanan açık verilerdeki kişisel alanlar okunmaz.

### Bilinçli olarak kabul edilmeyenler

- Forum, yorum, beğeni ya da topluluk sohbeti. Moderasyonsuz bir topluluk
  yüzeyi "satılık X" ilanlarıyla pazaryeri olmayı arka kapıdan geri getirir.
- Kronik arıza sitelerinden kazınmış (scrape) veri, TÜV/ADAC gibi lisanslı
  raporlar, üretici teknik servis bültenleri (TSB).
- Puan, skor ya da "alınır/alınmaz" hükmü.

## Commit mesajları

Türkçe (ASCII, aksansız da olabilir) ve açıklayıcı: ne bozuktu, neden
önemliydi, nasıl doğrulandı.
