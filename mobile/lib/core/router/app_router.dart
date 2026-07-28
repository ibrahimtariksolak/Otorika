import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../features/auth/login_screen.dart';
import '../../features/auth/register_screen.dart';
import '../../features/chronic_issues/chronic_issues_screen.dart';
import '../../features/diagnosis/diagnosis_form_screen.dart';
import '../../features/diagnosis/diagnosis_result_screen.dart';
import '../../features/home/home_screen.dart';
import '../../features/splash/splash_screen.dart';
import '../../features/vehicles/vehicle_detail_screen.dart';
import '../../features/vehicles/vehicle_form_screen.dart';
import '../../features/vehicles/vehicles_list_screen.dart';
import '../providers/auth_provider.dart';

/// Riverpod'un AuthState degisikliklerini GoRouter'in Listenable
/// beklentisine kopruleyen kucuk bir adapter. redirect() her navigasyonda
/// senkron cagrildigi icin GoRouter'in ne zaman yeniden degerlendirme
/// yapmasi gerektigini bilmesi gerekir -- refreshListenable bunun icin var.
class _AuthRefreshNotifier extends ChangeNotifier {
  _AuthRefreshNotifier(Ref ref) {
    ref.listen<AuthState>(authProvider, (_, __) => notifyListeners());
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
      final loc = state.matchedLocation;

      if (auth.status == AuthStatus.initial || auth.status == AuthStatus.loading) {
        return loc == '/splash' ? null : '/splash';
      }

      // Auth durumu artik cozuldu. Web'deki gibi: ana ekran (kronik ariza
      // aramasi da dahil, ileride eklenecek) hesap gerektirmeden gezilebilir.
      // Sadece kisisel ozellikler (Araclarim ve alt sayfalari, teshis akisi)
      // giris ister -- asagidaki `isProtected` kontrolu.
      if (loc == '/splash') return '/home';

      final isProtected = loc.startsWith('/vehicles');
      if (isProtected && !auth.isAuthenticated) return '/login';

      final isAuthOnlyRoute = loc == '/login' || loc == '/register';
      if (auth.isAuthenticated && isAuthOnlyRoute) return '/home';

      return null;
    },
    routes: [
      GoRoute(path: '/splash', builder: (context, state) => const SplashScreen()),
      GoRoute(path: '/login', builder: (context, state) => const LoginScreen()),
      GoRoute(path: '/register', builder: (context, state) => const RegisterScreen()),
      GoRoute(path: '/home', builder: (context, state) => const HomeScreen()),
      GoRoute(
        path: '/chronic-issues',
        builder: (context, state) => const ChronicIssuesScreen(),
      ),
      GoRoute(path: '/vehicles', builder: (context, state) => const VehiclesListScreen()),
      GoRoute(path: '/vehicles/new', builder: (context, state) => const VehicleFormScreen()),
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
