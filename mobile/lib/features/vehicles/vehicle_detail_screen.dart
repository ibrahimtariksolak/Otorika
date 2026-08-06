import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_animate/flutter_animate.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/api/api_exception.dart';
import '../../core/models/diagnosis_result.dart';
import '../../core/providers/api_provider.dart';
import '../../core/providers/auth_provider.dart';
import '../../core/providers/diagnosis_provider.dart';
import '../../core/providers/vehicle_provider.dart';
import '../../core/theme/app_theme.dart';
import '../../shared/widgets/confirm_dialog.dart';
import '../../shared/widgets/empty_state.dart';
import '../../shared/widgets/inline_error.dart';
import '../../shared/widgets/score_ring.dart';

const _urgencyText = {
  'low': 'Düşük',
  'medium': 'Orta',
  'high': 'Yüksek',
  'critical': 'Kritik',
};

/// Web'in ayni palet mantigiyla (basari/uyari/tehlike) urgency rengini dondurur.
Color? _urgencyColor(BuildContext context, String? level) {
  final colors = context.appColors;
  switch (level) {
    case 'low':
      return colors.success;
    case 'medium':
      return colors.accent;
    case 'high':
    case 'critical':
      return colors.danger;
    default:
      return null;
  }
}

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
          '$label silinecek. Bu araca ait tüm teşhis kayıtları, bakım geçmişi '
          've sağlık pasaportu da birlikte silinir. Bu işlem geri alınamaz.',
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

  Future<void> _clearDiagnoses(BuildContext context, WidgetRef ref, int count) async {
    final messenger = ScaffoldMessenger.of(context);

    final approved = await confirmAction(
      context,
      title: 'Teşhis geçmişini temizle',
      description: '$count teşhis kaydı silinecek. Bu işlem geri alınamaz.',
      confirmLabel: 'Temizle',
      destructive: true,
    );
    if (!approved) return;

    final token = ref.read(authProvider).token;
    if (token == null) return;
    try {
      await ref.read(apiClientProvider).clearDiagnoses(vehicleId, token);
      await ref.read(diagnosisHistoryProvider(vehicleId).notifier).refresh();
      _toast(messenger, 'Teşhis geçmişi temizlendi.');
    } on ApiException catch (e) {
      _toast(messenger, e.message);
    }
  }

  Future<void> _deleteDiagnosis(
    ScaffoldMessengerState messenger,
    WidgetRef ref,
    DiagnosisResult diagnosis,
  ) async {
    final token = ref.read(authProvider).token;
    if (token == null) return;
    try {
      await ref.read(apiClientProvider).deleteDiagnosis(
            vehicleId: vehicleId,
            diagnosisId: diagnosis.id,
            token: token,
          );
    } on ApiException catch (e) {
      _toast(messenger, e.message);
    }
    // Basari da hata da olsa listeyi sunucudaki GERCEK durumla tazeliyoruz:
    // Dismissible karti zaten ekrandan kaldirdi, silme basarisiz olduysa
    // kart geri gelmeli.
    await ref.read(diagnosisHistoryProvider(vehicleId).notifier).refresh();
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final vehicleAsync = ref.watch(vehicleByIdProvider(vehicleId));
    final passportAsync = ref.watch(healthPassportProvider(vehicleId));
    final diagnosesAsync = ref.watch(diagnosisHistoryProvider(vehicleId));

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
                    child: Row(
                      children: [
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text('${vehicle.brand} ${vehicle.model}',
                                  style: Theme.of(context)
                                      .textTheme
                                      .titleLarge
                                      ?.copyWith(fontWeight: FontWeight.w600)),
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
                        passportAsync.when(
                          data: (passport) => passport != null
                              ? Column(
                                  children: [
                                    ScoreRing(score: passport.score),
                                    const SizedBox(height: 4),
                                    Text('Sağlık skoru',
                                        style: Theme.of(context).textTheme.bodySmall),
                                  ],
                                )
                              : const SizedBox.shrink(),
                          loading: () => const SizedBox(
                            width: 24,
                            height: 24,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          ),
                          error: (_, __) => const SizedBox.shrink(),
                        ),
                      ],
                    ),
                  ),
                ).animate().fadeIn(duration: 250.ms),
                const SizedBox(height: 16),
                Material(
                  color: Theme.of(context).colorScheme.primary,
                  borderRadius: BorderRadius.circular(16),
                  child: InkWell(
                    borderRadius: BorderRadius.circular(16),
                    onTap: () {
                      HapticFeedback.lightImpact();
                      context.push('/vehicles/$vehicleId/diagnosis/new');
                    },
                    // Tum alt agac sabit: tek bir `const` ile isaretlemek,
                    // her yeniden cizimde bu agacin yeniden kurulmasini
                    // engeller.
                    child: const Padding(
                      padding: EdgeInsets.symmetric(horizontal: 20, vertical: 18),
                      child: Row(
                        children: [
                          Icon(Icons.medical_services_outlined, color: Colors.white),
                          SizedBox(width: 14),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text('Yeni teşhis iste',
                                    style: TextStyle(
                                        color: Colors.white, fontWeight: FontWeight.w600)),
                                Text('Arıza belirtini tarif et, AI teşhisi al',
                                    style: TextStyle(color: Colors.white70, fontSize: 12)),
                              ],
                            ),
                          ),
                          Icon(Icons.arrow_forward_rounded, color: Colors.white),
                        ],
                      ),
                    ),
                  ),
                ).animate().fadeIn(delay: 80.ms, duration: 250.ms),
                const SizedBox(height: 12),
                // Bakim gunlugu: teshis tek seferlik, bakim kaydi sureklidir --
                // kullaniciyi uygulamaya geri getiren asil giris noktasi bu.
                Card(
                  margin: EdgeInsets.zero,
                  child: ListTile(
                    contentPadding:
                        const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
                    onTap: () {
                      HapticFeedback.lightImpact();
                      context.push('/vehicles/$vehicleId/maintenance');
                    },
                    leading: CircleAvatar(
                      backgroundColor:
                          Theme.of(context).colorScheme.primary.withValues(alpha: 0.12),
                      foregroundColor: Theme.of(context).colorScheme.primary,
                      child: const Icon(Icons.build_outlined, size: 19),
                    ),
                    title: const Text(
                      'Bakım geçmişi',
                      style: TextStyle(fontWeight: FontWeight.w600),
                    ),
                    subtitle: const Text('Yapılan bakımları ve masrafları kaydet'),
                    trailing: const Icon(Icons.chevron_right_rounded),
                  ),
                ).animate().fadeIn(delay: 120.ms, duration: 250.ms),
                const SizedBox(height: 24),
                Row(
                  children: [
                    Expanded(
                      child: Text('Teşhis geçmişi',
                          style: Theme.of(context).textTheme.titleSmall),
                    ),
                    // "Temizle" YALNIZCA silinecek bir sey varken gorunur.
                    // Bos listede duran bir temizleme dugmesi, kullaniciya
                    // olmayan bir veri oldugunu dusundururdu.
                    if ((diagnosesAsync.valueOrNull?.length ?? 0) > 0)
                      TextButton.icon(
                        onPressed: () => _clearDiagnoses(
                          context,
                          ref,
                          diagnosesAsync.valueOrNull!.length,
                        ),
                        icon: const Icon(Icons.delete_sweep_outlined, size: 18),
                        label: const Text('Geçmişi temizle'),
                        style: TextButton.styleFrom(
                          foregroundColor: context.appColors.danger,
                          visualDensity: VisualDensity.compact,
                        ),
                      ),
                  ],
                ),
                const SizedBox(height: 12),
                diagnosesAsync.when(
                  loading: () => const Padding(
                    padding: EdgeInsets.symmetric(vertical: 24),
                    child: Center(child: CircularProgressIndicator()),
                  ),
                  error: (err, _) => InlineError(
                    message: InlineError.friendly(err),
                    padding: const EdgeInsets.symmetric(vertical: 16),
                    onRetry: () => ref.read(diagnosisHistoryProvider(vehicleId).notifier).refresh(),
                  ),
                  data: (diagnoses) {
                    if (diagnoses.isEmpty) {
                      return const EmptyState(
                        icon: Icons.medical_information_outlined,
                        title: 'Henüz bir teşhis kaydı yok',
                        subtitle: 'Yukarıdaki "Yeni teşhis iste" ile ilk AI teşhisini alabilirsin.',
                        padding: EdgeInsets.symmetric(vertical: 24),
                      );
                    }
                    return Column(
                      children: diagnoses
                          .map((d) => _DiagnosisHistoryTile(
                                vehicleId: vehicleId,
                                diagnosis: d,
                                onDelete: () => _deleteDiagnosis(
                                  ScaffoldMessenger.of(context),
                                  ref,
                                  d,
                                ),
                              ))
                          .toList(),
                    );
                  },
                ),
              ],
            ),
          );
        },
      ),
    );
  }
}

class _DiagnosisHistoryTile extends StatelessWidget {
  final String vehicleId;
  final DiagnosisResult diagnosis;
  final VoidCallback onDelete;

  const _DiagnosisHistoryTile({
    required this.vehicleId,
    required this.diagnosis,
    required this.onDelete,
  });

  @override
  Widget build(BuildContext context) {
    final text = _urgencyText[diagnosis.urgencyLevel];
    final color = _urgencyColor(context, diagnosis.urgencyLevel);
    final colors = context.appColors;

    // Kaydirarak silme, bakim ekranindaki desenle ayni -- her satira ayri bir
    // cop kutusu ikonu koymaktan daha temiz ve iki ekran ayni davraniyor.
    return Dismissible(
      key: ValueKey(diagnosis.id),
      direction: DismissDirection.endToStart,
      confirmDismiss: (_) => confirmAction(
        context,
        title: 'Teşhis kaydını sil',
        description: 'Bu teşhis kaydı silinecek. Bu işlem geri alınamaz.',
        confirmLabel: 'Sil',
        destructive: true,
      ),
      onDismissed: (_) => onDelete(),
      background: Container(
        alignment: Alignment.centerRight,
        padding: const EdgeInsets.only(right: 20),
        margin: const EdgeInsets.only(bottom: 10),
        decoration: BoxDecoration(
          color: colors.danger.withValues(alpha: 0.12),
          borderRadius: BorderRadius.circular(12),
        ),
        child: Icon(Icons.delete_outline_rounded, color: colors.danger, size: 20),
      ),
      child: Padding(
        padding: const EdgeInsets.only(bottom: 10),
        child: Card(
          margin: EdgeInsets.zero,
          child: ListTile(
            contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
            onTap: () => context.push('/vehicles/$vehicleId/diagnosis/${diagnosis.id}'),
            title: Text(
              diagnosis.userDescription,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
            ),
            subtitle: diagnosis.llmDiagnosis != null
                ? Text(diagnosis.llmDiagnosis!,
                    maxLines: 1, overflow: TextOverflow.ellipsis)
                : null,
            trailing: (text != null && color != null)
                ? Chip(
                    label: Text(text, style: const TextStyle(fontSize: 11)),
                    backgroundColor: color.withValues(alpha: 0.12),
                    labelStyle: TextStyle(color: color),
                    visualDensity: VisualDensity.compact,
                    materialTapTargetSize: MaterialTapTargetSize.shrinkWrap,
                  )
                : null,
          ),
        ),
      ),
    );
  }
}
