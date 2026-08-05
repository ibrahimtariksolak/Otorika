import 'package:flutter/material.dart';
import 'package:flutter_animate/flutter_animate.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/providers/diagnosis_provider.dart';
import '../../shared/widgets/inline_error.dart';

const _urgencyLabel = {
  'low': 'Düşük aciliyet',
  'medium': 'Orta aciliyet',
  'high': 'Yüksek aciliyet',
  'critical': 'Kritik aciliyet',
};

const _confidenceLabel = {
  'low': 'Düşük güven',
  'medium': 'Orta güven',
  'high': 'Yüksek güven',
};

class DiagnosisResultScreen extends ConsumerWidget {
  final String vehicleId;
  final String diagnosisId;

  const DiagnosisResultScreen({super.key, required this.vehicleId, required this.diagnosisId});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final diagnosisAsync = ref.watch(diagnosisByIdProvider(diagnosisId));
    final brand = Theme.of(context).colorScheme.primary;

    return Scaffold(
      appBar: AppBar(title: const Text('Teşhis sonucu')),
      body: diagnosisAsync.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (err, _) => Center(
          child: InlineError(
            message: InlineError.friendly(err),
            onRetry: () => ref.invalidate(diagnosisByIdProvider(diagnosisId)),
          ),
        ),
        data: (diagnosis) {
          final hasCost = diagnosis.estimatedCostMinTry != null || diagnosis.estimatedCostMaxTry != null;

          return SingleChildScrollView(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('Belirttiğin şikayet',
                            style: Theme.of(context).textTheme.bodySmall),
                        const SizedBox(height: 6),
                        Text(diagnosis.userDescription),
                      ],
                    ),
                  ),
                ).animate().fadeIn(duration: 250.ms),
                const SizedBox(height: 16),
                if (diagnosis.status == 'failed')
                  _FailedCard(vehicleId: vehicleId)
                else if (diagnosis.status == 'pending')
                  const Padding(
                    padding: EdgeInsets.symmetric(vertical: 30),
                    child: Center(child: CircularProgressIndicator()),
                  )
                else ...[
                  Container(
                    decoration: BoxDecoration(color: brand, borderRadius: BorderRadius.circular(16)),
                    padding: const EdgeInsets.all(18),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Wrap(
                          spacing: 8,
                          runSpacing: 8,
                          children: [
                            if (diagnosis.urgencyLevel != null)
                              _Pill(
                                text: _urgencyLabel[diagnosis.urgencyLevel] ?? diagnosis.urgencyLevel!,
                                icon: diagnosis.urgencyLevel == 'high' ||
                                        diagnosis.urgencyLevel == 'critical'
                                    ? Icons.warning_amber_rounded
                                    : Icons.info_outline_rounded,
                              ),
                            if (diagnosis.confidence != null)
                              _Pill(
                                text: _confidenceLabel[diagnosis.confidence] ?? diagnosis.confidence!,
                                icon: Icons.verified_outlined,
                              ),
                          ],
                        ),
                        const SizedBox(height: 14),
                        Text(
                          diagnosis.llmDiagnosis ?? '',
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 17,
                            fontWeight: FontWeight.w600,
                            height: 1.4,
                          ),
                        ),
                      ],
                    ),
                  ).animate().fadeIn(delay: 80.ms, duration: 250.ms),
                  if (diagnosis.probableCauses != null && diagnosis.probableCauses!.isNotEmpty) ...[
                    const SizedBox(height: 20),
                    Text('Olası nedenler', style: Theme.of(context).textTheme.titleSmall),
                    const SizedBox(height: 10),
                    ...diagnosis.probableCauses!.asMap().entries.map(
                          (entry) => Padding(
                            padding: const EdgeInsets.only(bottom: 8),
                            child: Card(
                              child: Padding(
                                padding: const EdgeInsets.all(14),
                                child: Row(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    CircleAvatar(
                                      radius: 11,
                                      backgroundColor: brand.withValues(alpha: 0.12),
                                      child: Text('${entry.key + 1}',
                                          style: TextStyle(fontSize: 11, color: brand)),
                                    ),
                                    const SizedBox(width: 10),
                                    Expanded(child: Text(entry.value)),
                                  ],
                                ),
                              ),
                            ),
                          ),
                        ),
                  ],
                  if (hasCost) ...[
                    const SizedBox(height: 12),
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(16),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text('Tahmini onarım maliyeti',
                                style: Theme.of(context).textTheme.bodySmall),
                            const SizedBox(height: 4),
                            Text(
                              '${diagnosis.estimatedCostMinTry?.toStringAsFixed(0)} — '
                              '${diagnosis.estimatedCostMaxTry?.toStringAsFixed(0)} TL',
                              style: Theme.of(context)
                                  .textTheme
                                  .titleMedium
                                  ?.copyWith(fontWeight: FontWeight.w600),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ],
                  if (diagnosis.matchedChronicIssue != null) ...[
                    const SizedBox(height: 12),
                    Container(
                      decoration: BoxDecoration(
                        color: brand.withValues(alpha: 0.06),
                        borderRadius: BorderRadius.circular(16),
                        border: Border.all(color: brand.withValues(alpha: 0.3), width: 1.5),
                      ),
                      padding: const EdgeInsets.all(16),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              Icon(Icons.storage_rounded, size: 15, color: brand),
                              const SizedBox(width: 6),
                              Text(
                                'Kronik arıza veritabanı eşleşmesi',
                                style: TextStyle(
                                    fontSize: 12, fontWeight: FontWeight.w600, color: brand),
                              ),
                            ],
                          ),
                          const SizedBox(height: 8),
                          Row(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Icon(Icons.verified_rounded, size: 16, color: brand),
                              const SizedBox(width: 6),
                              Expanded(
                                child: Text(
                                  diagnosis.matchedChronicIssue!.title,
                                  style: const TextStyle(fontWeight: FontWeight.w600),
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 8),
                          Text(diagnosis.matchedChronicIssue!.probableCause),
                          const SizedBox(height: 10),
                          Text(
                            'Bu teşhis, aynı marka/model için daha önce doğrulanmış bir kronik '
                            'arıza kaydına dayanıyor.',
                            style: Theme.of(context).textTheme.bodySmall,
                          ),
                        ],
                      ),
                    ),
                  ],
                  const SizedBox(height: 20),
                  Text(
                    'Bu bir ön teşhistir, kesin tanı için yetkili bir servisin fiziksel kontrolü gerekir.',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                  const SizedBox(height: 10),
                  Center(
                    child: TextButton.icon(
                      onPressed: () => context.push('/vehicles/$vehicleId/diagnosis/new'),
                      icon: const Icon(Icons.auto_awesome_rounded, size: 16),
                      label: const Text('Yeni teşhis'),
                    ),
                  ),
                ],
              ],
            ),
          );
        },
      ),
    );
  }
}

class _Pill extends StatelessWidget {
  final String text;
  final IconData? icon;

  const _Pill({required this.text, this.icon});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.15),
        borderRadius: BorderRadius.circular(999),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (icon != null) ...[
            Icon(icon, size: 12, color: Colors.white),
            const SizedBox(width: 4),
          ],
          Text(text, style: const TextStyle(color: Colors.white, fontSize: 11)),
        ],
      ),
    );
  }
}

class _FailedCard extends StatelessWidget {
  final String vehicleId;

  const _FailedCard({required this.vehicleId});

  @override
  Widget build(BuildContext context) {
    return Card(
      color: Theme.of(context).colorScheme.error.withValues(alpha: 0.06),
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          children: [
            Icon(Icons.error_outline_rounded, color: Theme.of(context).colorScheme.error, size: 26),
            const SizedBox(height: 10),
            const Text('Teşhis oluşturulamadı', style: TextStyle(fontWeight: FontWeight.w600)),
            const SizedBox(height: 6),
            Text(
              'AI servisine ulaşılamadı ya da geçerli bir yanıt alınamadı. Lütfen tekrar dene.',
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.bodySmall,
            ),
            const SizedBox(height: 14),
            TextButton.icon(
              onPressed: () => context.push('/vehicles/$vehicleId/diagnosis/new'),
              icon: const Icon(Icons.refresh_rounded, size: 16),
              label: const Text('Tekrar dene'),
            ),
          ],
        ),
      ),
    );
  }
}
