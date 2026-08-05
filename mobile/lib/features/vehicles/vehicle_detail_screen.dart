import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_animate/flutter_animate.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/models/diagnosis_result.dart';
import '../../core/providers/diagnosis_provider.dart';
import '../../core/providers/vehicle_provider.dart';
import '../../core/theme/app_theme.dart';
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

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final vehicleAsync = ref.watch(vehicleByIdProvider(vehicleId));
    final passportAsync = ref.watch(healthPassportProvider(vehicleId));
    final diagnosesAsync = ref.watch(diagnosisHistoryProvider(vehicleId));

    return Scaffold(
      appBar: AppBar(title: const Text('Araç detayı')),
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
                    child: Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 18),
                      child: Row(
                        children: [
                          const Icon(Icons.medical_services_outlined, color: Colors.white),
                          const SizedBox(width: 14),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: const [
                                Text('Yeni teşhis iste',
                                    style: TextStyle(
                                        color: Colors.white, fontWeight: FontWeight.w600)),
                                Text('Arıza belirtini tarif et, AI teşhisi al',
                                    style: TextStyle(color: Colors.white70, fontSize: 12)),
                              ],
                            ),
                          ),
                          const Icon(Icons.arrow_forward_rounded, color: Colors.white),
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
                Text('Teşhis geçmişi', style: Theme.of(context).textTheme.titleSmall),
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
                          .map((d) => _DiagnosisHistoryTile(vehicleId: vehicleId, diagnosis: d))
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

  const _DiagnosisHistoryTile({required this.vehicleId, required this.diagnosis});

  @override
  Widget build(BuildContext context) {
    final text = _urgencyText[diagnosis.urgencyLevel];
    final color = _urgencyColor(context, diagnosis.urgencyLevel);
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Card(
        child: ListTile(
          contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
          onTap: () => context.push('/vehicles/$vehicleId/diagnosis/${diagnosis.id}'),
          title: Text(
            diagnosis.userDescription,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
          ),
          subtitle: diagnosis.llmDiagnosis != null
              ? Text(diagnosis.llmDiagnosis!, maxLines: 1, overflow: TextOverflow.ellipsis)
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
    );
  }
}
