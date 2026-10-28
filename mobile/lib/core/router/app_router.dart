import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../features/auth/login_screen.dart';
import '../../features/auth/register_screen.dart';
import '../../features/chronic_issues/chronic_issues_screen.dart';
import '../../features/diagnosis/diagnosis_form_screen.dart';
import '../../features/diagnosis/diagnosis_result_screen.dart';
import '../../features/diagnosis/quick_diagnosis_screen.dart';
import '../../features/dtc/dtc_screen.dart';
import '../../features/home/home_screen.dart';
import '../../features/maintenance/maintenance_screen.dart';
import '../../features/onboarding/onboarding_screen.dart';
import '../../features/report/vehicle_report_screen.dart';
import '../../features/splash/splash_screen.dart';
import '../../features/vehicles/vehicle_detail_screen.dart';
import '../../features/vehicles/vehicle_form_screen.dart';
import '../../features/vehicles/vehicles_list_screen.dart';
import '../providers/auth_provider.dart';
import '../providers/onboarding_provider.dart';
import '../providers/vehicle_draft_provider.dart';

/// Riverpod'un AuthState degisikliklerini GoRouter'in Listenable
/// beklentisine kopruleyen kucuk bir adapter. redirect() her navigasyonda
/// senkron cagrildigi icin GoRouter'in ne zaman yeniden degerlendirme
/// yapmasi gerektigini bilmesi gerekir -- refreshListenable bunun icin var.
class _AuthRefreshNotifier extends ChangeNotifier {
  _AuthRefreshNotifier(Ref ref) {
    ref.listen<AuthState>(authProvider, (_, __) => notifyListeners());
    // Tanitim durumu da yonlendirmeyi etkiliyor; degistiginde GoRouter'in
    // yeniden degerlendirmesi gerekir. Bu satir olmadan tanitim
    // tamamlandiginda ekran degismezdi.
    ref.listen<OnboardingStatus>(onboardingProvider, (_, __) => notifyListeners());
  }
}

final routerProvider = Provider<GoRouter>((ref) {
  final refreshNotifier = _AuthRefreshNotifier(ref);
  ref.onDispose(refreshNotifier.dispose);

  return GoRouter(
    initialLocation: '/splash',
    refreshListenable: refreshNotifier,
    redirect: (context, state) {
      final auth = ref.read(authProvider);
      final onboarding = ref.read(onboardingProvider);
      final loc = state.matchedLocation;

      // Hem auth hem tanitim durumu cozulene kadar splash'te bekle.
      // Tanitim durumu bilinmeden karar vermek, tanitimin bir an gorunup
      // kaybolmasina ya da hic gorunmemesine yol acardi.
      final resolving = auth.status == AuthStatus.initial ||
          auth.status == AuthStatus.loading ||
          onboarding == OnboardingStatus.unknown;
      if (resolving) {
        return loc == '/splash' ? null : '/splash';
      }

      // Tanitim once gelir -- ama giris yapmis kullaniciya gosterilmez.
      // Uygulamayi yeniden kuran ama hesabi olan biri icin tanitim
      // gereksiz bir engel olurdu.
      if (onboarding == OnboardingStatus.pending && !auth.isAuthenticated) {
        return loc == '/onboarding' ? null : '/onboarding';
      }
      // Tanitim bitmisse orada kalinmamali.
      if (onboarding == OnboardingStatus.done && loc == '/onboarding') {
        return '/home';
      }

      // Auth durumu artik cozuldu. Web'deki gibi: ana ekran (kronik ariza
      // aramasi da dahil) hesap gerektirmeden gezilebilir. Sadece kisisel
      // ozellikler (Araclarim ve alt sayfalari, teshis akisi) giris ister --
      // asagidaki `isProtected` kontrolu.
      //
      // VARIS NOKTASI OTURUMA GORE DEGISIR: giris yapmis kullanici
      // uygulamayi actiginda kendi garajini gormeli, tanitim niteligindeki
      // genel ana ekrani degil. Web'de ayni sorun daha gorunurdu -- giris
      // yapmis kullanici ana sayfaya donup "Ucretsiz hesap olustur" karti
      // goruyordu, yani urun ona zaten sahip oldugu seyi satiyordu.
      //
      // Mobilde /home bir TANITIM sayfasi degil, menu niteliginde bir hub
      // (satin alma raporu, kronik arizalar, ariza kodu...). Bu yuzden ondan
      // uzaklastirmiyoruz, yalnizca varsayilan varisi degistiriyoruz;
      // kullanici hub'a istedigi zaman donebilmeli.
      if (loc == '/splash') {
        return auth.isAuthenticated ? '/vehicles' : '/home';
      }

      final isProtected = loc.startsWith('/vehicles');
      if (isProtected && !auth.isAuthenticated) return '/login';

      final isAuthOnlyRoute = loc == '/login' || loc == '/register';
      if (auth.isAuthenticated && isAuthOnlyRoute) {
        // Hizli teshisten "garajina ekle" ile gelen kullanici giris/kayit
        // biter bitmez arac formuna gitmeli -- garaj listesine dusup aracini
        // bastan secmek zorunda kalmamali (bkz. vehicle_draft_provider).
        return ref.read(vehicleDraftProvider) != null ? '/vehicles/new' : '/vehicles';
      }

      return null;
    },
    routes: [
      GoRoute(path: '/splash', builder: (context, state) => const SplashScreen()),
      GoRoute(
        path: '/onboarding',
        builder: (context, state) => const OnboardingScreen(),
      ),
      GoRoute(path: '/login', builder: (context, state) => const LoginScreen()),
      GoRoute(path: '/register', builder: (context, state) => const RegisterScreen()),
      GoRoute(path: '/home', builder: (context, state) => const HomeScreen()),
      GoRoute(
        path: '/chronic-issues',
        builder: (context, state) => const ChronicIssuesScreen(),
      ),
      // Satin alma oncesi rapor da kronik ariza aramasi gibi herkese acik --
      // hesap gerektirmez (bkz. yukaridaki isProtected kontrolu yalnizca
      // /vehicles altini kapsar).
      GoRoute(
        path: '/vehicle-report',
        builder: (context, state) => const VehicleReportScreen(),
      ),
      // Girissiz teshis: /vehicle-report ile ayni desen (isProtected yalnizca
      // /vehicles altini kapsar). Sonuc kaydedilmez.
      GoRoute(
        path: '/diagnosis/quick',
        builder: (context, state) => const QuickDiagnosisScreen(),
      ),
      GoRoute(path: '/dtc', builder: (context, state) => const DtcScreen()),
      GoRoute(path: '/vehicles', builder: (context, state) => const VehiclesListScreen()),
      GoRoute(path: '/vehicles/new', builder: (context, state) => const VehicleFormScreen()),
      // '/vehicles/:id' EN SONDA tanimli; bu rota ondan once gelmeli, aksi
      // halde ':id' "new"/"edit" gibi sabit parcalari da yutar.
      GoRoute(
        path: '/vehicles/:id/edit',
        builder: (context, state) =>
            VehicleFormScreen(vehicleId: state.pathParameters['id']),
      ),
      GoRoute(
        path: '/vehicles/:id/maintenance',
        builder: (context, state) =>
            MaintenanceScreen(vehicleId: state.pathParameters['id']!),
      ),
      GoRoute(
        path: '/vehicles/:id/diagnosis/new',
        builder: (context, state) =>
            DiagnosisFormScreen(vehicleId: state.pathParameters['id']!),
      ),
      GoRoute(
        path: '/vehicles/:id/diagnosis/:diagnosisId',
        builder: (context, state) => DiagnosisResultScreen(
          vehicleId: state.pathParameters['id']!,
          diagnosisId: state.pathParameters['diagnosisId']!,
        ),
      ),
      GoRoute(
        path: '/vehicles/:id',
        builder: (context, state) => VehicleDetailScreen(vehicleId: state.pathParameters['id']!),
      ),
    ],
  );
});
