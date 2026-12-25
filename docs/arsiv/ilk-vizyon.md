> **ARŞİV — geçerli değil.** Bu, projenin ilk vizyon belgesidir ve bugünkü
> ürünü TANIMLAMAZ. Buradaki birçok fikir bilinçli olarak reddedildi:
> sağlık/risk skoru (puan verilmiyor; alembic 0008), ikinci el değerleme
> (alembic 0009), LLM teşhisi (varsayılan kapalı), topluluk forumu
> (2026-08-13'te iptal). Güncel ilkeler için README.md "Duruşumuz" ve
> CLAUDE.md'ye bakın. Belge tarihsel bağlam için saklanıyor.

# Otorika — Akıllı Araç Sağlığı ve Değer Platformu

## 1. Vizyon

Araç sahibi olmanın iki büyük belirsizliği var: "Arabamda ne var, ne kadar tutar, kime güveneyim?" ve "Bu araç gerçekten bu fiyata değer mi, beni kandırıyorlar mı?". Otorika bu iki soruyu tek bir üründe, tek bir veri modeliyle (araç geçmişi + sağlık skoru) çözer. Bu birleşim projeyi sıradan bir "CRUD app"ten çıkarıp gerçek bir ürün vizyonuna taşır — portfolyoda öne çıkan kısım da bu sentez.

**Tek cümlelik pitch:** "Aracınızın sağlık pasaportunu tutan, arızalarını AI ile teşhis edip size en uygun servisi bulan, marka/model bazlı bilinen kronik arızaları gösteren ve ikinci el alım-satımda gerçek değerini ve risklerini ortaya koyan akıllı platform."

**Referans alınan modeller:** kronikarizalar.com (topluluk katkılı, moderasyonlu kronik arıza veritabanı: marka/model bazlı belirti, çözüm, maliyet bilgisi) ve andcetin.com (uzman editöryel derin analiz: "1.2 PureTech'in ölüm kalım savaşı", "DSG DQ200 sorunları", "Volvo XC90 kronik sorunları" gibi motor/şanzıman bazlı teknik incelemeler). Otorika bu iki yaklaşımı (topluluk + uzman) birleştirip AI teşhis ve değerleme motoruna doğrudan bağlayarak, statik bir içerik sitesinden öteye taşır.

## 2. Hedef Kullanıcı

- Araç sahibi (arıza/bakım tarafı)
- İkinci el araç alıcısı/satıcısı (değerleme/dolandırıcılık tespiti tarafı)
- Servis işletmeleri (talep alan taraf, B2B gelir kapısı)

## 3. Temel Modüller

### Modül A — AI Arıza Teşhisi & Servis Eşleştirme
- Kullanıcı arızayı metin, ses veya fotoğraf/videoyla anlatır.
- LLM (Claude API) ön teşhis yapar: olası nedenler, aciliyet seviyesi, tahmini maliyet aralığı.
- Konuma göre servis eşleştirme, servis puanları, fiyat karşılaştırma.
- Her teşhis, aracın "sağlık pasaportuna" otomatik işlenir.

### Modül B — Araç Değerleme & Dolandırıcılık Tespiti
- İlan verilerinden (plaka/şasi no ile) piyasa fiyatı tahmini (ML regresyon modeli).
- Kilometre tutarsızlığı, hasar kaydı, aşırı/düşük fiyat anomali tespiti.
- Aracın Otorika'daki geçmiş bakım/arıza kayıtları varsa (Modül A'dan), değerleme buna göre ayarlanır — **bu bağlantı projenin asıl farkı.**

### Modül C — Araç Sağlık Pasaportu (bağlayıcı katman)
- Her araç için tekil kayıt: bakım geçmişi, arıza teşhisleri, servis faturaları, hasar/km verisi.
- Skorlama: 0–100 arası "araç sağlık skoru", satış ilanında güven rozeti olarak gösterilir.
- Bu modül A ve B'yi birbirine bağlayan, projeyi "iki ayrı app" olmaktan çıkarıp tek ürün yapan parça.

### Modül D — Kronik Arızalar Veritabanı (asıl "boy gösterisi" — projenin görünür farkı)
- Marka/model/**motor kodu** bazlı bilinen kronik arıza kayıtları: örn. "1.2 PureTech zincir sorunu", "DQ200 kuru kavramalı DSG sorunları", "Volvo XC90 hava süspansiyon arızası", "BMW N13 vs B38 karşılaştırması".
- İki içerik katmanı:
  - **Topluluk katkılı** (kronikarizalar.com modeli): kullanıcılar kendi arızalarını, belirtilerini, çözüm/maliyetini paylaşır → moderasyon → doğrulanmış kayıt.
  - **Editöryel/uzman derin analiz** (andcetin.com modeli): motor/şanzıman grubu bazlı teknik incelemeler, hangi üretim yılı/versiyonun sorunlu olduğu, "tutulmayan/tutulması gereken" model önerileri.
- Her kayıt alanları: marka, model, motor kodu, üretim yıl aralığı, belirti, olası neden, tahmini onarım maliyeti, kaynak tipi (topluluk/editöryel), doğrulama/oy sayısı, güven seviyesi.
- **Diagnosis modülüyle (A) entegrasyon:** Kullanıcı arızasını tarif ettiğinde, LLM önce bu veritabanında ilgili marka/model/motor için arama yapar (RAG — retrieval-augmented generation). Eşleşme varsa "bu modelde bilinen kronik bir arıza" olarak işaretlenir, teşhis güvenilirliği ve isabet oranı belirgin şekilde artar, LLM'in halüsinasyon riski azalır.
- **Valuation modülüyle (B) entegrasyon:** Bir aracın marka/model/motoru kronik arıza kaydına sahipse, fiyat tahmini ve risk skoru otomatik ayarlanır; ilan/değerleme raporunda "bu motor grubunda bilinen kronik arıza var" uyarısı gösterilir.
- Bu modül, projeyi "teşhis + değerleme" ikilisinden çıkarıp gerçek bir **araç zekası platformuna** taşıyan, canlı sunumda en çok "vay be" etkisi yaratacak parça.

## 4. Kullanıcı Akışları (özet)

1. **Arıza akışı:** Fotoğraf/ses/metin girişi → kronik arıza veritabanında model/motor eşleşmesi → LLM teşhisi (bu bağlamla zenginleştirilmiş) → maliyet tahmini → servis listesi → randevu talebi → sonuç pasaporta işlenir.
2. **Alım-satım akışı:** Plaka/şasi girişi → geçmiş veri + ilan verisi + o model/motor için bilinen kronik arıza kayıtları çekimi → fiyat tahmini + risk skoru → rapor.
3. **Satıcı akışı:** Aracını platforma kaydet → sağlık skorunu ilanında göster → güvenilirlik avantajıyla daha hızlı satış.
4. **Keşif akışı:** Kullanıcı bir model/motor arar (örn. "1.6 CRDi") → o gruba ait tüm bilinen kronik arızaları, belirtileri ve maliyetlerini içeren sayfa → "bu aracı almalı mıyım" kararına doğrudan katkı.

## 5. Teknik Mimari

| Katman | Teknoloji |
|---|---|
| Mobil | React Native (tek codebase, iOS/Android) |
| Web (ilan/rapor görüntüleme) | Next.js |
| Backend | Node.js (NestJS) veya Python (FastAPI), modüler monolith → gerekirse mikroservis |
| AI/NLP teşhis | Claude API (metin+görsel analiz, tool-calling ile yapılandırılmış çıktı) |
| Fiyat tahmin modeli | Python, scikit-learn/XGBoost, ayrı bir "ml-service" |
| Görsel hasar tespiti | Görüntü sınıflandırma modeli (fine-tuned CV modeli veya Claude vision) |
| Veritabanı | PostgreSQL (ana veri), pgvector (embedding/benzerlik araması), Redis (cache) |
| Dosya depolama | S3-uyumlu obje depolama (fotoğraf/ses) |
| Harita/konum | Mapbox |
| Kimlik doğrulama | Auth0 veya kendi JWT altyapın |
| Altyapı | Docker + CI/CD (GitHub Actions), tek bulut sağlayıcı (Railway/Render/AWS) |

**Mimari not:** Modüler monolith ile başla (portfolyo/geliştirme hızı için doğru seçim), ileride "ml-service" ve "diagnosis-service" ayrı süreçlere çıkarılabilir şekilde tasarla — bu ölçeklenebilirlik farkındalığını gösterir, mülakatlarda konuşulacak güçlü bir konu.

**Kronik arıza RAG akışı:** Kullanıcı arıza tarif ettiğinde önce `pgvector` ile marka/model/motor koduna göre embedding araması yapılır, eşleşen kronik arıza kayıtları bulunur, bu kayıtlar Claude API'ye bağlam (context) olarak verilir ve teşhis bu bağlamla üretilir. Bu, hem cevap kalitesini artırır hem de "AI'ı nasıl güvenilir kullanırım" sorusuna somut bir teknik cevap sunar — portfolyoda vurgulanmaya değer bir mimari karar.

## 6. Temel Veri Modeli (özet varlıklar)

- `User` (sahip/alıcı/servis rolleri)
- `Vehicle` (plaka, şasi no, marka/model/yıl, km)
- `HealthPassport` (vehicle_id, skor, güncellenme geçmişi)
- `DiagnosisRequest` (girdi tipi, LLM çıktısı, maliyet tahmini, durum)
- `ServiceProvider` (konum, puan, uzmanlık alanı)
- `Appointment`
- `Listing` (satış ilanı, fiyat, ML tahmini, risk skoru)
- `ValuationReport`
- `ChronicIssue` (marka, model, motor_kodu, üretim_yıl_aralığı, belirti, olası_neden, tahmini_maliyet, kaynak_tipi [topluluk/editöryel], doğrulama_sayısı, güven_seviyesi, embedding_vektörü)
- `ChronicIssueReport` (kullanıcının gönderdiği ham kronik arıza bildirimi, moderasyon durumu)

## 7. MVP Kapsamı (Faz 1 — ~6-8 hafta, portfolyo için yeterli)

1. Kullanıcı girişi, araç ekleme
2. **Kronik arıza veritabanı — elle derlenmiş 30-50 kayıtlık seed veri** (PureTech zincir sorunu, DQ200 DSG, Toyota 1.5 motor yatağı, N13 vs B38 gibi bilinen, kamuya açık kaynaklardan araştırılmış vakalar) + marka/model arama sayfası
3. Metin tabanlı arıza teşhisi (Claude API), kronik arıza veritabanıyla RAG destekli + maliyet tahmini
4. Statik/basit servis listesi + harita gösterimi (gerçek zamanlı randevu sonraya)
5. Plaka girişiyle basit fiyat tahmini (sınırlı, örnek veri seti ile eğitilmiş model), kronik arıza uyarısıyla zenginleştirilmiş rapor
6. Sağlık pasaportu: teşhis geçmişini gösteren basit profil sayfası

**Faz 1'de bilinçli olarak dışarıda bırakılanlar:** ödeme, gerçek servis entegrasyonları, canlı ilan scraping, ses/görsel teşhis, kullanıcıdan kronik arıza gönderimi (moderasyon akışı) — bunlar Faz 2/3.

## 8. Faz 2 / Faz 3 Roadmap

- **Faz 2:** Fotoğraf/ses girişiyle teşhis, gerçek ilan verisi entegrasyonu (scraping veya API), randevu/ödeme akışı, servis işletmeleri için panel, kullanıcıdan kronik arıza gönderimi + moderasyon paneli (kronikarizalar.com modeli), editöryel derin analiz içerikleri (andcetin.com modeli — motor/şanzıman bazlı uzman yazıları).
- **Faz 3:** Hasar tespiti için görsel model, dolandırıcılık tespit algoritması, sigorta/UBI entegrasyonuna açık API, gerçek zamanlı bildirimler, kronik arıza kayıtlarının toplu istatistiğinden ("bu motor grubunda X şikayet oranı") otomatik güvenilirlik skoru üretimi.

## 9. Neden Portfolyoda Dikkat Çeker

- **Tek özellik değil, sentez:** Üç ayrı problem alanını (teşhis, değerleme, kronik arıza istihbaratı) ortak veri modeliyle birleştiren "sağlık pasaportu" konsepti, ürün düşüncesi gösterir — sadece kod değil.
- **Gerçek AI kullanımı (RAG):** Chatbot değil, kronik arıza veritabanıyla zenginleştirilmiş (retrieval-augmented) teşhis + ML fiyat modeli — LLM'i "süslemek" için değil, karar destek için ve halüsinasyonu azaltacak şekilde kullanıyorsun. Bu, "AI özelliği ekledim" ile "AI'ı doğru mühendislikle kullandım" arasındaki farkı gösterir.
- **Somut, tanıdık referans noktası:** kronikarizalar.com ve andcetin.com gibi gerçek, bilinen sitelerin en iyi yanlarını (topluluk verisi + uzman analizi) alıp AI ile birleştirdiğini anlatabilirsin — jüri/mülakatçı için soyut değil, karşılaştırılabilir bir fikir.
- **Uçtan uca:** Mobil + web + backend + ML + RAG + veri modeli — full-stack + ML/AI yetkinliğini tek projede gösterir.
- **Anlatılabilir hikaye:** Mülakatta "neden bu üç modülü birleştirdim" sorusuna güçlü bir cevabın var (veri sinerjisi, güven mekanizması, kronik arıza istihbaratının hem teşhisi hem fiyatı nasıl daha isabetli yaptığı).

## 10. Demo Senaryosu Önerisi (canlı sunum için)

1. Bir marka/model/motor ara (örn. "1.2 PureTech") → o gruba ait bilinen kronik arızaları (zincir sorunu, belirtiler, maliyet) gösteren sayfayı aç.
2. Bir araç ekle, arızayı yaz ("motor çalışırken tıkırtı sesi geliyor") → AI'ın kronik arıza veritabanına bakarak ürettiği teşhisi ve maliyet tahminini göster; "bu modelde bilinen bir kronik arıza" etiketinin nasıl belirdiğini vurgula.
3. Aynı aracı "satışa çıkar" → sağlık pasaportu ve kronik arıza uyarısıyla birlikte yükselen/düşen güven skorunu göster.
4. Başka bir aracı plaka ile sorgula → fiyat tahmini + kronik arıza kaynaklı risk uyarısını göster.

Bu dört adımlık demo, projenin bütün hikayesini 2-3 dakikada, en çarpıcı özellikle (kronik arıza istihbaratı) başlayarak anlatır.

## 11. Teknik Zorluklar & Yaklaşım

| Zorluk | Yaklaşım |
|---|---|
| Gerçek fiyat/ilan verisi yok | Sentetik/örnek veri seti oluştur, modeli bunun üzerinde eğit, "gerçek veriyle ölçeklenir" notunu README'de belirt |
| LLM teşhisinin güvenilirliği | Yapılandırılmış prompt + "kesinlik seviyesi" alanı döndür, "bu bir ön teşhistir, servis onayı gerekir" uyarısı ekle |
| Servis verisi eksikliği | MVP'de küçük, elle girilmiş örnek servis listesiyle başla |
| Ölçeklenebilirlik algısı | Mimaride servis sınırlarını net çiz (yukarıdaki modüler monolith notu), README'de "nasıl mikroservise bölünür" bölümü ekle |
| Kronik arıza verisi nereden gelecek | MVP'de kamuya açık, bilinen vakalardan (forumlar, uzman incelemeleri, teknik servis bültenleri) elle derlenmiş 30-50 kayıtlık seed veri kullan; kaynakları dipnot olarak belirt, "gerçek üründe topluluk + moderasyon modeliyle ölçeklenir" notunu README'ye ekle |

## 12. Yasal ve Lisans Durumu

*Not: Bu bölüm genel bilgi amaçlıdır, hukuki danışmanlık yerine geçmez. Ürünü gerçek kullanıcı verisiyle ticari olarak yayınlamadan önce KVKK ve fikri mülkiyet konusunda uzman bir avukata danışılmalıdır.*

### Şu an (Faz 1 — portfolyo/demo): risk minimuma indirilmiş yaklaşım

- **Kronik arıza içeriği:** kronikarizalar.com/andcetin.com'un metinleri/veritabanı kayıtları birebir kopyalanmaz. Kavram (marka/model bazlı bilinen arıza gösterme) serbestçe kullanılabilir — telif yalnızca somut ifadeyi korur, fikri değil. Seed veri bağımsız araştırmayla (forum, teknik servis bülteni, genel bilgi) elle yazılır ve kaynak dipnotlanır.
- **Fiyat/ilan verisi:** sahibinden.com gibi sitelerden canlı scraping **yapılmaz** — kullanım koşulları bunu açıkça yasaklıyor ve FSEK/haksız rekabet kapsamında dava riski taşıyor. Bunun yerine sentetik/örnek veri seti ile ML modeli eğitilir; README'de "gerçek veri kaynağı entegre edilebilir" notu yer alır.
- **Plaka/şasi/hasar sorgulama:** TRAMER/SBM gibi resmi kayıtlara gerçek zamanlı erişim **kurulmaz** (yetkisiz erişim yasak). MVP'de kullanıcının kendi beyan ettiği veya örnek/demo verisiyle çalışılır.
- **Kişisel veri:** Gerçek kullanıcı hesabı/kişisel veri toplanmıyorsa (yalnızca demo/test verisiyle çalışılıyorsa) KVKK yükümlülüğü doğmaz. Gerçek kullanıcı kaydı açılırsa bile en az veri toplama ilkesiyle ilerlenir.

### İleride (Faz 2/3 — gerçek ürün): önceden netleştirilmesi gerekenler

- İlan/fiyat verisi için resmi API veya veri ortaklığı (ör. ilan sitesiyle anlaşma) ya da tamamen kullanıcı beyanına dayalı model.
- TRAMER/SBM benzeri resmi araç geçmişi verisine erişim için yetkili kurumla ortaklık/entegrasyon başvurusu.
- KVKK uyumu: aydınlatma metni, açık rıza akışları, gerekiyorsa VERBİS kaydı, veri saklama/imha politikası.
- Topluluk katkılı kronik arıza gönderimleri için moderasyon + kullanım şartları (iftira/yanlış bilgi sorumluluğunu kullanıcıya yükleyen sözleşme metni).
- Claude API'nin ticari kullanım şartlarına (Anthropic kullanım politikaları) uyum kontrolü.
- Marka adı (ör. "Otorika") için tescilli marka çakışması kontrolü (Türk Patent ve Marka Kurumu sorgusu).
