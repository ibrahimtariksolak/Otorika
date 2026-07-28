import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../models/diagnosis_result.dart';
import '../models/health_passport.dart';
import 'api_provider.dart';
import 'auth_provider.dart';

/// Bir aracin teshis gecmisi -- vehicleId'ye gore parametrelenmis, .family
/// kullanarak her arac icin ayri bir cache/state tutulur.
final diagnosisHistoryProvider =
    StateNotifierProvider.family<DiagnosisHistoryNotifier, AsyncValue<List<DiagnosisResult>>, String>(
  (ref, vehicleId) => DiagnosisHistoryNotifier(ref, vehicleId),
);

class DiagnosisHistoryNotifier extends StateNotifier<AsyncValue<List<DiagnosisResult>>> {
  final Ref ref;
  final String vehicleId;

  DiagnosisHistoryNotifier(this.ref, this.vehicleId) : super(const AsyncValue.loading()) {
    refresh();
  }

  Future<void> refresh() async {
    final token = ref.read(authProvider).token;
    if (token == null) return;
    state = const AsyncValue.loading();
    try {
      final list = await ref.read(apiClientProvider).listDiagnoses(vehicleId, token);
      state = AsyncValue.data(list);
    } catch (e, st) {
      state = AsyncValue.error(e, st);
    }
  }
}

/// Saglik pasaportu henuz hesaplanmamis olabilir (404) -- web'deki
/// `.catch(() => null)` deseniyle ayni, sessizce null donduruyoruz.
final healthPassportProvider = FutureProvider.family<HealthPassport?, String>((ref, vehicleId) async {
  final token = ref.read(authProvider).token;
  if (token == null) return null;
  try {
    return await ref.read(apiClientProvider).getHealthPassport(vehicleId, token);
  } catch (_) {
    return null;
  }
});

/// Tek bir teshis kaydinin detayi (sonuc ekrani icin).
final diagnosisByIdProvider = FutureProvider.family<DiagnosisResult, String>((ref, diagnosisId) async {
  final token = ref.read(authProvider).token;
  if (token == null) throw Exception('Oturum bulunamadı');
  return ref.read(apiClientProvider).getDiagnosis(diagnosisId, token);
});
