<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/wordmark-on-dark.svg">
    <img src="docs/brand/wordmark.svg" alt="Otorika" width="320">
  </picture>
</p>

<p align="center">
  İkinci el araçlar için kaynaklı arıza ve muayene bilgisi platformu
</p>

<p align="center">
  <img src="docs/tanitim.gif" alt="Otorika tanıtım animasyonu" width="800">
</p>

## Genel bakış

İkinci el araç alırken karar çoğunlukla satıcının beyanına ve dağınık forum
yorumlarına dayanır. Otorika, bir modelin bilinen kronik arızalarını ve resmî
muayene istatistiklerini tek raporda toplar; alıcının ekspertize gitmeden önce
neye bakacağını ve satıcıya ne soracağını bilmesini sağlar.

Her bilginin kaynağı kayıtla birlikte gösterilir. Platform puan ya da "alınır /
alınmaz" hükmü vermez; verinin yetersiz olduğu yerde bunu açıkça belirtir.

Web ve mobil uygulama aynı API üzerinden çalışır. Raporlar kurallara dayalı
üretilir, yapay zekâ modeli kullanılmaz: aynı veri ve aynı girdi her zaman aynı
sonucu verir.

## Özellikler

| Özellik | Açıklama |
|---|---|
| **Satın alma öncesi rapor** | Kronik arıza kayıtları, kayıtta varsa tahmini onarım aralığı, satıcıya sorulacaklar ve yazdırılabilir kontrol listesi. Hesap gerekmez. |
| **Muayene istatistikleri** | Modelin, aynı yaştaki araçların ortalamasını aştığı sistemler. |
| **Arıza kodu sözlüğü** | 249 jenerik OBD kodunun Türkçe anlamı, aciliyeti ve olası nedenleri. |
| **Karşılaştırma** | İki veya üç modelin sistem bazında yan yana incelenmesi. |
| **Garaj** | Kullanıcının kendi araçları için bakım ve masraf kaydı. |

## Veri

| Kaynak | İçerik | Kapsam |
|---|---|---|
| NHTSA (ABD) | Kullanıcı şikâyetlerinden gruplanmış arıza kayıtları | 8.831 kayıt |
| Editoryal | Türkiye'de yaygın modeller için elle derlenen kayıtlar | 285 kayıt |
| DVSA MOT (Birleşik Krallık) | Zorunlu araç muayenesi sonuçları | 8.314 istatistik |

Arıza kayıtları 35 marka ve 492 modeli kapsar. Kayıtların yaklaşık %97'si ABD
kaynaklıdır; bu nedenle Renault, Fiat, Dacia ve Peugeot gibi markalarda kapsam
henüz sınırlıdır. Bu boşluğu kapatacak
[editoryal katkılar](CONTRIBUTING.md) önceliklidir.

## Duruşumuz

- **Puan verilmez.** Şikâyet sayısı, yoldaki araç sayısı bilinmeden
  güvenilirliği değil satış hacmini yansıtır.
- **Kıyassız oran yayınlanmaz.** Her muayene oranı, aynı yaştaki araçların
  ortalamasıyla birlikte verilir.
- **"Veri yok", "sorun yok" demek değildir.** Kayıt bulunmadığında rapor bunu
  açıkça yazar.
- **Ölçülmeyen, ölçülmüş gibi sunulmaz.** MOT muayenesi motoru ve şanzımanı
  kapsamaz; rapor bunu belirtir.

## Teknolojiler

| Katman | Teknoloji |
|---|---|
| API | FastAPI, SQLAlchemy, Alembic |
| Veritabanı | PostgreSQL, pgvector |
| Web | Next.js, TypeScript, Tailwind CSS |
| Mobil | Flutter, Riverpod |

## Kurulum

Gereksinimler: Docker ve Node.js.

```bash
git clone https://github.com/ibrahimtariksolak/otorika.git
cd otorika
cp .env.example .env

# API ve veritabanı
docker compose up -d db api
docker compose exec api alembic upgrade head
docker compose exec api python -m seed.load_seed
docker compose exec api python -m seed.load_mot

# Web arayüzü
cd frontend
npm install
npm run dev
```

Web arayüzü `http://localhost:3000`, API dokümantasyonu
`http://localhost:8000/docs` adresinde açılır. Docker'sız kurulum ve diğer
ayrıntılar [teknik dokümanda](docs/TEKNIK.md#kurulum), mobil uygulama
[mobile/README.md](mobile/README.md) dosyasındadır.

## Dokümantasyon

- [Teknik doküman](docs/TEKNIK.md): mimari, API, veri hatları, test ve dağıtım
- [Katkı rehberi](CONTRIBUTING.md)
- [Güvenlik politikası](SECURITY.md)
- [Üçüncü taraf lisansları](THIRD_PARTY_NOTICES.md)

## Lisans

Kaynak kod [MIT lisansı](LICENSE) ile sunulur. Otorika adı ve logosu bu lisansın
kapsamında değildir. Muayene verisi: *Contains public sector information licensed
under the Open Government Licence v3.0.*

Otorika ön bilgilendirme amaçlıdır; ekspertizin veya yetkili servis kontrolünün
yerini tutmaz.
