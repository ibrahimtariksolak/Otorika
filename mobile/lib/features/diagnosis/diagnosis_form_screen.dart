import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/api/api_exception.dart';
import '../../core/providers/api_provider.dart';
import '../../core/providers/auth_provider.dart';
import '../../core/providers/vehicle_provider.dart';
import '../../shared/widgets/app_button.dart';
import '../../shared/widgets/error_banner.dart';
import '../../shared/widgets/scanning_indicator.dart';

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

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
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
                const ScanningIndicator()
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
