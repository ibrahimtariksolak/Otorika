import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_animate/flutter_animate.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/api/api_exception.dart';
import '../../core/providers/api_provider.dart';
import '../../core/providers/auth_provider.dart';
import '../../core/providers/vehicle_provider.dart';
import '../../shared/widgets/app_button.dart';
import '../../shared/widgets/error_banner.dart';

const _loadingSteps = [
  'Belirtiler analiz ediliyor...',
  'Kronik arıza veritabanı taranıyor...',
  'Benzer kayıtlar karşılaştırılıyor...',
  'Olası nedenler değerlendiriliyor...',
  'Teşhis hazırlanıyor...',
];

class DiagnosisFormScreen extends ConsumerStatefulWidget {
  final String vehicleId;

  const DiagnosisFormScreen({super.key, required this.vehicleId});

  @override
  ConsumerState<DiagnosisFormScreen> createState() => _DiagnosisFormScreenState();
}

class _DiagnosisFormScreenState extends ConsumerState<DiagnosisFormScreen> {
  final _controller = TextEditingController();
  bool _loading = false;
  String? _error;
  int _stepIndex = 0;
  Timer? _stepTimer;

  @override
  void dispose() {
    _controller.dispose();
    _stepTimer?.cancel();
    super.dispose();
  }

  void _startStepAnimation() {
    _stepIndex = 0;
    _stepTimer?.cancel();
    _stepTimer = Timer.periodic(const Duration(milliseconds: 2600), (_) {
      if (!mounted) return;
      setState(() => _stepIndex = (_stepIndex + 1).clamp(0, _loadingSteps.length - 1));
    });
  }

  Future<void> _submit() async {
    if (_controller.text.trim().length < 10) {
      setState(() => _error = 'Belirtiyi biraz daha detaylı tarif edebilir misin?');
      return;
    }
    final token = ref.read(authProvider).token;
    if (token == null) return;

    setState(() {
      _loading = true;
      _error = null;
    });
    _startStepAnimation();

    try {
      final result = await ref.read(apiClientProvider).createDiagnosis(
            vehicleId: widget.vehicleId,
            userDescription: _controller.text.trim(),
            token: token,
          );
      if (mounted) context.pushReplacement('/vehicles/${widget.vehicleId}/diagnosis/${result.id}');
    } on ApiException catch (e) {
      setState(() {
        _error = e.message;
        _loading = false;
      });
      _stepTimer?.cancel();
    }
  }

  @override
  Widget build(BuildContext context) {
    final vehicleAsync = ref.watch(vehicleByIdProvider(widget.vehicleId));
    final brand = vehicleAsync.valueOrNull;

    return Scaffold(
      appBar: AppBar(title: const Text('AI teşhisi iste')),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (brand != null)
                Text(
                  '${brand.brand} ${brand.model}',
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600),
                ),
              const SizedBox(height: 6),
              Text(
                'Yaşadığın belirtiyi mümkün olduğunca detaylı tarif et — ne zaman ortaya '
                'çıkıyor, hangi koşullarda fark ediliyor gibi detaylar teşhisin isabetini artırır.',
                style: Theme.of(context).textTheme.bodySmall,
              ),
              const SizedBox(height: 20),
              if (_loading)
                _ScanningIndicator(stepIndex: _stepIndex)
              else ...[
                TextField(
                  controller: _controller,
                  maxLines: 6,
                  decoration: const InputDecoration(
                    hintText: 'Örn. soğuk havada motor titriyor, rölantide arıza lambası '
                        'yanıp sönüyor, hızlanırken gecikme oluyor...',
                  ),
                ),
                if (_error != null) ...[
                  const SizedBox(height: 10),
                  ErrorBanner(message: _error!),
                ],
                const SizedBox(height: 18),
                AppButton(
                  label: 'AI teşhisi al',
                  icon: Icons.auto_awesome_rounded,
                  onPressed: _submit,
                  loading: _loading,
                ),
                const SizedBox(height: 10),
                Text(
                  'Bu bir ön teşhistir, kesin tanı için yetkili bir servise başvurman gerekir.',
                  textAlign: TextAlign.center,
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

class _ScanningIndicator extends StatelessWidget {
  final int stepIndex;

  const _ScanningIndicator({required this.stepIndex});

  @override
  Widget build(BuildContext context) {
    final brand = Theme.of(context).colorScheme.primary;
    return Card(
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 36),
        child: Column(
          children: [
            SizedBox(
              width: 64,
              height: 64,
              child: Stack(
                alignment: Alignment.center,
                children: [
                  Container(
                    decoration: BoxDecoration(color: brand.withValues(alpha: 0.12), shape: BoxShape.circle),
                  )
                      .animate(onPlay: (c) => c.repeat())
                      .scale(
                        begin: const Offset(0.7, 0.7),
                        end: const Offset(1.2, 1.2),
                        duration: 1200.ms,
                      )
                      .fadeOut(duration: 1200.ms),
                  Icon(Icons.auto_awesome_rounded, color: brand, size: 26),
                ],
              ),
            ),
            const SizedBox(height: 18),
            Text(
              _loadingSteps[stepIndex],
              key: ValueKey(stepIndex),
              style: Theme.of(context).textTheme.bodySmall,
            ).animate().fadeIn(duration: 250.ms),
          ],
        ),
      ),
    );
  }
}
