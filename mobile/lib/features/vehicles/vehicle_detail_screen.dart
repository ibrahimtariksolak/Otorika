import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/api/api_exception.dart';
import '../../core/providers/api_provider.dart';
import '../../core/providers/auth_provider.dart';
import '../../core/providers/vehicle_provider.dart';
import '../../core/theme/app_theme.dart';
import '../../shared/widgets/confirm_dialog.dart';
import '../../shared/widgets/inline_error.dart';

/*
  Saglik puani (health_passport.score) BILEREK gosterilmiyor. Olculdu
  (2026-12-25): puan bakim kayitlarindan degil, yalnizca LLM teshislerinin
  aciliyetinden dusulerek hesaplaniyor (app/services/health_score_service.py).
  LLM kapaliyken her arac sonsuza dek "100" gorunurdu -- "veri yok"u "sorun
  yok" diye sunmak. Web'de de ayni sebeple kaldirildi.

  Teshis gecmisi ve "Yeni teshis iste" de kaldirildi: teshis LLM'e bagli ve
  backend'de varsayilan kapali (Settings.llm_enabled).
*/

class VehicleDetailScreen extends ConsumerWidget {
  final String vehicleId;

  const VehicleDetailScreen({super.key, required this.vehicleId});

  /// Kullaniciya kisa bir geri bildirim. Sessiz basari, islemin gercekten
  /// olup olmadigini belirsiz birakir.
  ///
  /// [messenger] BuildContext yerine dogrudan aliniyor: bu ekran silme
  /// sonrasi baska bir rotaya gidiyor ve o anda kendi context'i artik
  /// gecerli olmayabilir. ScaffoldMessenger uygulama kokunde durdugu icin
  /// navigasyondan SAG cikar -- yeter ki referansi onceden almis olalim.
  void _toast(ScaffoldMessengerState messenger, String message) {
    messenger
      ..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(content: Text(message)));
  }

  Future<void> _deleteVehicle(BuildContext context, WidgetRef ref, String label) async {
    final messenger = ScaffoldMessenger.of(context);
    final router = GoRouter.of(context);

    final approved = await confirmAction(
      context,
      title: 'Aracı sil',
      // Somut olmasi onemli: kullanici yalnizca araci degil, ona bagli TUM
      // gecmisini de kaybediyor. Bunu onay aninda soylemek gerekir.
      description:
          '$label silinecek. Bu araca ait bakım geçmişi de birlikte silinir. '
          'Bu işlem geri alınamaz.',
      confirmLabel: 'Sil',
      destructive: true,
    );
    if (!approved) return;

    final token = ref.read(authProvider).token;
    if (token == null) return;
    try {
      await ref.read(apiClientProvider).deleteVehicle(vehicleId, token);
      await ref.read(vehiclesProvider.notifier).refresh();
      router.go('/vehicles');
      _toast(messenger, 'Araç silindi.');
    } on ApiException catch (e) {
      _toast(messenger, e.message);
    }
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final vehicleAsync = ref.watch(vehicleByIdProvider(vehicleId));

    return Scaffold(
      appBar: AppBar(
        title: const Text('Araç detayı'),
        actions: [
          // Yikici islem ana ekranda dogrudan bir buton degil, menu icinde:
          // yanlislikla dokunma ihtimalini dusuruyor.
          PopupMenuButton<String>(
            onSelected: (value) {
              if (value == 'edit') {
                context.push('/vehicles/$vehicleId/edit');
              } else if (value == 'delete') {
                final vehicle = vehicleAsync.valueOrNull;
                final label = vehicle == null
                    ? 'Bu araç'
                    : '${vehicle.brand} ${vehicle.model} (${vehicle.year})';
                _deleteVehicle(context, ref, label);
              }
            },
            itemBuilder: (context) => [
              const PopupMenuItem(
                value: 'edit',
                child: ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: Icon(Icons.edit_outlined, size: 20),
                  title: Text('Aracı düzenle'),
                ),
              ),
              PopupMenuItem(
                value: 'delete',
                child: ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: Icon(Icons.delete_outline_rounded,
                      size: 20, color: context.appColors.danger),
                  title: Text('Aracı sil',
                      style: TextStyle(color: context.appColors.danger)),
                ),
              ),
            ],
          ),
        ],
      ),
      body: vehicleAsync.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (err, _) => Center(
          child: InlineError(
            message: InlineError.friendly(err),
            onRetry: () => ref.invalidate(vehicleByIdProvider(vehicleId)),
          ),
        ),
        data: (vehicle) {
          return SingleChildScrollView(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(18),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('${vehicle.brand} ${vehicle.model}',
                            style: Theme.of(context).textTheme.titleLarge),
                        const SizedBox(height: 4),
                        Text(
                          [
                            '${vehicle.year}',
                            '${vehicle.mileageKm} km',
                            if (vehicle.engineCode != null) vehicle.engineCode!,
                            if (vehicle.plate != null) vehicle.plate!,
                          ].join(' · '),
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 12),
                _RowLink(
                  icon: Icons.assignment_outlined,
                  title: 'Satın alma öncesi rapor',
                  subtitle: 'Bu modelin bilinen kayıtları ve muayene oranları',
                  onTap: () => context.push('/vehicle-report'),
                ),
                const SizedBox(height: 8),
                // Bakim gunlugu: kullaniciyi uygulamaya geri getiren asil
                // giris noktasi; kayitlar yalnizca bu araca aittir.
                _RowLink(
                  icon: Icons.build_outlined,
                  title: 'Bakım geçmişi',
                  subtitle: 'Yapılan bakımları ve masrafları kaydet',
                  onTap: () => context.push('/vehicles/$vehicleId/maintenance'),
                ),
              ],
            ),
          );
        },
      ),
    );
  }
}

class _RowLink extends StatelessWidget {
  const _RowLink({
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.onTap,
  });

  final IconData icon;
  final String title;
  final String subtitle;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    return Card(
      margin: EdgeInsets.zero,
      child: ListTile(
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
        onTap: () {
          HapticFeedback.lightImpact();
          onTap();
        },
        leading: Icon(icon, size: 20, color: colors.foregroundDim),
        title: Text(title, style: const TextStyle(fontWeight: FontWeight.w700)),
        subtitle: Text(subtitle),
        trailing: Icon(Icons.chevron_right_rounded, color: colors.foregroundDim),
      ),
    );
  }
}
