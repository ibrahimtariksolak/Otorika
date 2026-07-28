import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../models/vehicle.dart';
import 'api_provider.dart';
import 'auth_provider.dart';

/// Arac listesini tutan basit bir StateNotifier. Web'deki dashboard
/// sayfasinin (frontend/src/app/dashboard/page.tsx) useEffect + useState
/// mantiginin Riverpod karsiligi -- create sonrasi refresh() ile yeniden
/// cekilebilir.
class VehiclesNotifier extends StateNotifier<AsyncValue<List<Vehicle>>> {
  final Ref ref;

  VehiclesNotifier(this.ref) : super(const AsyncValue.loading()) {
    refresh();
  }

  Future<void> refresh() async {
    final token = ref.read(authProvider).token;
    if (token == null) {
      state = const AsyncValue.data([]);
      return;
    }
    state = const AsyncValue.loading();
    try {
      final vehicles = await ref.read(apiClientProvider).listVehicles(token);
      state = AsyncValue.data(vehicles);
    } catch (e, st) {
      state = AsyncValue.error(e, st);
    }
  }
}

final vehiclesProvider = StateNotifierProvider<VehiclesNotifier, AsyncValue<List<Vehicle>>>((ref) {
  return VehiclesNotifier(ref);
});

/// Tek bir aracin detayi -- vehicle listesi zaten cekilmisse onun icinden
/// bulmayi dener (ekstra istek atmadan), yoksa API'den taze ceker.
final vehicleByIdProvider = FutureProvider.family<Vehicle, String>((ref, id) async {
  final listState = ref.read(vehiclesProvider);
  final cached = listState.valueOrNull?.where((v) => v.id == id).toList();
  if (cached != null && cached.isNotEmpty) return cached.first;

  final token = ref.read(authProvider).token;
  if (token == null) throw Exception('Oturum bulunamadı');
  return ref.read(apiClientProvider).getVehicle(id, token);
});
