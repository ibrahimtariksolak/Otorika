# Otorika Mobile

Flutter ile yazılmış Otorika mobil istemcisi. Web arayüzüyle (`../frontend`) aynı
backend'i (`/api/v1`) kullanır; tasarım dili (renkler, marka/model autocomplete
verisi) web ile bilinçli olarak aynı tutuldu.

## Mimari

- **State management:** Riverpod (`flutter_riverpod`)
- **Navigasyon:** go_router, auth durumuna göre otomatik yönlendirme (`core/router/app_router.dart`)
- **HTTP:** Dio (`core/api/api_client.dart`) — web'deki `frontend/src/lib/api.ts` ile birebir aynı uçlar
- **Token saklama:** `flutter_secure_storage` (Android Keystore / iOS Keychain)
- **Animasyon:** `flutter_animate` — web'deki Framer Motion geçişlerinin karşılığı

## Kurulum

```bash
cd mobile
flutter pub get
flutter run
```

Web'deki gibi hesap açmadan da gezilebilir — kronik arıza veritabanı herkese
açık, sadece "Araçlarım" ve teşhis akışı giriş ister.

## Backend adresi

- Android emulator: varsayılan olarak `http://10.0.2.2:8000/api/v1` kullanılır
  (emulator'den host makineye köprü).
- iOS simulator: `http://localhost:8000/api/v1` (varsayılan).
- Fiziksel cihaz / canlı backend: `flutter run --dart-define=API_BASE_URL=https://<backend-url>/api/v1`
  (canlı yayına alma adımları için kök dizindeki `README.md` → "Canlı yayına
  alma (deployment)" bölümüne bakın).

Yerelde çalıştırıyorsan backend'in `docker compose up` ile ayakta olduğundan
emin ol.

## App ikonu

`assets/icon/icon.png` (düz, marka renginde arka plan) ve
`assets/icon/icon_foreground.png` (Android adaptive icon için şeffaf ön plan)
kaynak görsellerinden, `pubspec.yaml`'daki `flutter_launcher_icons`
konfigürasyonu ile tüm platform/boyutlardaki launcher icon dosyaları üretilir.
Kaynak görselleri veya rengi değiştirdikten sonra (ya da ilk kurulumda) şunu
çalıştırman yeterli:

```bash
flutter pub get
dart run flutter_launcher_icons
```

## Store yayın hazırlığı (bilgi amaçlı)

- **Android `applicationId`:** `com.otorika.mobile` olarak ayarlandı (Flutter'ın
  varsayılan `com.example.*` değeri Play Store'a yüklenemez). Gerçek bir
  yayın öncesi bunu kendi domain'inize göre güncellemek isteyebilirsiniz
  (`android/app/build.gradle.kts`).
- **iOS `PRODUCT_BUNDLE_IDENTIFIER`:** aynı şekilde `com.otorika.mobile` (bkz.
  `ios/Runner.xcodeproj/project.pbxproj`).
- **Release imzalama:** Android release build'i hâlâ debug key ile imzalanıyor
  (`android/app/build.gradle.kts` içindeki `TODO`) — gerçek Play Store yayını
  için kendi keystore'unuzu oluşturup imzalama ayarlarını eklemeniz gerekir.
- Ekran görüntüleri, gizlilik politikası, mağaza açıklaması gibi Play
  Console/App Store Connect'e özgü adımlar (hesap gerektirdiği için) bu
  kapsamda ele alınmadı.

## Neler var

Web ile özellik paritesi hedeflenmiştir: giriş/kayıt (opsiyonel — hesapsız
gezinme desteklenir), araç ekleme/listeleme (marka/model/motor autocomplete),
sağlık pasaportu skoru, AI destekli teşhis akışı, teşhis geçmişi ve herkese
açık kronik arıza veritabanı arama (marka/model filtresi + semantik "belirti
tarif et" modu).

## Bilinen sınırlamalar

- Bu proje büyük ölçüde Flutter/Dart SDK'sı bulunmayan bir sandbox ortamında
  yazıldı; gerçek derleme/çalıştırma testleri kullanıcı tarafında yapıldı.
  Beklenmedik bir derleme/çalışma zamanı hatasıyla karşılaşırsan bildir,
  birlikte düzeltelim.
- Servis eşleştirme/harita modülü (Mapbox) mobilde de yok — bu, projenin
  genelinde kapsam dışı bırakıldı.
