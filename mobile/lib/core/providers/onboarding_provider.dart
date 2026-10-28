import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

const _onboardingStorageKey = 'otorika_onboarding_seen';

/// Tanitimin gosterilip gosterilmeyecegi.
///
/// Uc durum var ve ucu de gerekli:
///   unknown -> depodan henuz okunmadi. Bu ani "gosterme" ya da "gosterme"
///              diye yorumlamak yanlis olurdu: ilkinde tanitim hic
///              acilmadan kaybolur, ikincisinde her acilista bir an
///              yanlis ekran gorunur.
///   pending -> gosterilmeli
///   done    -> gosterilmemeli
enum OnboardingStatus { unknown, pending, done }

/// Tanitim durumunu kalici olarak saklar.
///
/// Neden secure storage: uygulamada zaten kullaniliyor (token icin) ve
/// ikinci bir depolama bagimliligi eklemek, tek bir bayrak icin gereksiz.
/// Bu deger hassas degil; buradaki tercih guvenlik degil tutarlilik.
class OnboardingNotifier extends StateNotifier<OnboardingStatus> {
  OnboardingNotifier() : super(OnboardingStatus.unknown) {
    _load();
  }

  final _storage = const FlutterSecureStorage();

  Future<void> _load() async {
    try {
      final value = await _storage.read(key: _onboardingStorageKey);
      state = value == 'true' ? OnboardingStatus.done : OnboardingStatus.pending;
    } catch (_) {
      // Depo okunamazsa tanitimi GOSTER. Alternatifi (atla) daha kotu:
      // uygulamayi ilk kez acan kullanici tanitimi hic gormeden ana
      // ekranda kalirdi. Fazladan bir kez gostermek zararsiz.
      state = OnboardingStatus.pending;
    }
  }

  /// Tanitim tamamlandi. Yazma basarisiz olursa durumu yine de `done`
  /// yapiyoruz -- kullanici tanitimi bitirdi, ayni oturumda tekrar
  /// gostermek yanlis olur.
  Future<void> complete() async {
    try {
      await _storage.write(key: _onboardingStorageKey, value: 'true');
    } catch (_) {
      // Yoksayiliyor: bir sonraki acilista tekrar cikmasi, kullaniciyi
      // simdi bir ekrana hapsetmekten iyidir.
    }
    state = OnboardingStatus.done;
  }

  /// Testler ve "tanitimi tekrar goster" gibi ayarlar icin.
  Future<void> reset() async {
    try {
      await _storage.delete(key: _onboardingStorageKey);
    } catch (_) {
      // Yoksayiliyor.
    }
    state = OnboardingStatus.pending;
  }
}

final onboardingProvider =
    StateNotifierProvider<OnboardingNotifier, OnboardingStatus>(
  (ref) => OnboardingNotifier(),
);
