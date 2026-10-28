import 'package:flutter/material.dart';
import 'package:flutter_animate/flutter_animate.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/providers/diagnosis_provider.dart';
import '../../shared/widgets/diagnosis_result_body.dart';
import '../../shared/widgets/inline_error.dart';

class DiagnosisResultScreen extends ConsumerWidget {
  final String vehicleId;
  final String diagnosisId;

  const DiagnosisResultScreen({super.key, required this.vehicleId, required this.diagnosisId});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final diagnosisAsync = ref.watch(diagnosisByIdProvider(diagnosisId));
    void newDiagnosis() => context.push('/vehicles/$vehicleId/diagnosis/new');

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
        data: (diagnosis) => SingleChildScrollView(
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
                      Text('Belirttiğin şikayet', style: Theme.of(context).textTheme.bodySmall),
                      const SizedBox(height: 6),
                      Text(diagnosis.userDescription),
                    ],
                  ),
                ),
              ).animate().fadeIn(duration: 250.ms),
              const SizedBox(height: 16),
              DiagnosisResultBody(result: diagnosis, onRetry: newDiagnosis, onNew: newDiagnosis),
            ],
          ),
        ),
      ),
    );
  }
}
