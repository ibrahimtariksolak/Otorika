import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../api/api_exception.dart';
import '../models/user.dart';
import 'api_provider.dart';

const _tokenStorageKey = 'otorika_token';

enum AuthStatus { initial, loading, authenticated, unauthenticated }

class AuthState {
  final AuthStatus status;
  final String? token;
  final AppUser? user;
  final String? error;

  const AuthState({required this.status, this.token, this.user, this.error});

  const AuthState.initial() : this(status: AuthStatus.initial);

  bool get isAuthenticated => status == AuthStatus.authenticated && token != null;

  AuthState copyWith({AuthStatus? status, String? token, AppUser? user, String? error}) {
    return AuthState(
      status: status ?? this.status,
      token: token ?? this.token,
      user: user ?? this.user,
      error: error,
    );
  }
}

/// Web'deki AuthProvider/useAuth'un (frontend/src/lib/auth-context.tsx)
/// mobil karsiligi. Token, localStorage yerine flutter_secure_storage'da
/// (Android Keystore / iOS Keychain destekli) saklanir.
class AuthNotifier extends StateNotifier<AuthState> {
  final Ref ref;
  final _storage = const FlutterSecureStorage();

  AuthNotifier(this.ref) : super(const AuthState.initial()) {
    _restoreSession();
  }

  Future<void> _restoreSession() async {
    // ONEMLI: bu fonksiyon constructor'dan "fire and forget" cagriliyor --
    // yakalanmamis herhangi bir exception (storage okuma dahil) durumu
    // sonsuza kadar `initial`de birakip splash ekraninda kilitlenmeye
    // sebep olur. Bu yuzden EN DISTAKI try/catch de dahil olmak uzere her
    // adim guvenceye alinmis olmali.
    try {
      String? token;
      try {
        token = await _storage.read(key: _tokenStorageKey);
      } catch (_) {
        token = null;
      }

      if (token == null) {
        state = state.copyWith(status: AuthStatus.unauthenticated);
        return;
      }

      state = state.copyWith(status: AuthStatus.loading, token: token);
      try {
        final user = await ref.read(apiClientProvider).me(token);
        state = state.copyWith(status: AuthStatus.authenticated, token: token, user: user);
      } catch (_) {
        // Token gecersiz/suresi dolmus ya da backend'e ulasilamiyor --
        // sessizce cikis yaptir, kullanici giris ekranindan devam etsin.
        try {
          await _storage.delete(key: _tokenStorageKey);
        } catch (_) {
          // yoksay
        }
        state = const AuthState(status: AuthStatus.unauthenticated);
      }
    } catch (_) {
      // Beklenmeyen herhangi bir hata -- yine de splash'te kilitlenmemek
      // icin kullaniciyi giris ekranina yonlendir.
      state = const AuthState(status: AuthStatus.unauthenticated);
    }
  }

  Future<void> login({required String email, required String password}) async {
    state = state.copyWith(status: AuthStatus.loading, error: null);
    try {
      final api = ref.read(apiClientProvider);
      final token = await api.login(email: email, password: password);
      final user = await api.me(token);
      await _storage.write(key: _tokenStorageKey, value: token);
      state = AuthState(status: AuthStatus.authenticated, token: token, user: user);
    } on ApiException catch (e) {
      state = state.copyWith(status: AuthStatus.unauthenticated, error: e.message);
      rethrow;
    }
  }

  Future<void> register({
    required String email,
    required String fullName,
    required String password,
  }) async {
    state = state.copyWith(status: AuthStatus.loading, error: null);
    try {
      final api = ref.read(apiClientProvider);
      await api.register(email: email, fullName: fullName, password: password);
      await login(email: email, password: password);
    } on ApiException catch (e) {
      state = state.copyWith(status: AuthStatus.unauthenticated, error: e.message);
      rethrow;
    }
  }

  Future<void> logout() async {
    await _storage.delete(key: _tokenStorageKey);
    state = const AuthState(status: AuthStatus.unauthenticated);
  }
}

final authProvider = StateNotifierProvider<AuthNotifier, AuthState>((ref) {
  return AuthNotifier(ref);
});
