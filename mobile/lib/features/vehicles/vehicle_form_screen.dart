import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/api/api_exception.dart';
import '../../core/providers/api_provider.dart';
import '../../core/providers/auth_provider.dart';
import '../../core/providers/vehicle_provider.dart';
import '../../shared/widgets/app_button.dart';
import '../../shared/widgets/vehicle_picker.dart';
import '../../shared/widgets/error_banner.dart';

class VehicleFormScreen extends ConsumerStatefulWidget {
  const VehicleFormScreen({super.key});

  @override
  ConsumerState<VehicleFormScreen> createState() => _VehicleFormScreenState();
}

class _VehicleFormScreenState extends ConsumerState<VehicleFormScreen> {
  final _formKey = GlobalKey<FormState>();
  VehicleSelection _selection = VehicleSelection(year: DateTime.now().year);
  final _mileageController = TextEditingController(text: '0');
  final _plateController = TextEditingController();
  final _vinController = TextEditingController();
  bool _loading = false;
  String? _error;

  @override
  void dispose() {
    _mileageController.dispose();
    _plateController.dispose();
    _vinController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (_selection.brand.trim().isEmpty || _selection.model.trim().isEmpty) {
      setState(() => _error = 'Marka ve model gerekli.');
      return;
    }
    if (!_formKey.currentState!.validate()) return;

    final token = ref.read(authProvider).token;
    if (token == null) return;

    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final vehicle = await ref.read(apiClientProvider).createVehicle(
            brand: _selection.brand.trim(),
            model: _selection.model.trim(),
            engineCode: _selection.engineCode.trim().isEmpty
                ? null
                : _selection.engineCode.trim(),
            year: _selection.year ?? DateTime.now().year,
            mileageKm: int.tryParse(_mileageController.text) ?? 0,
            plate: _plateController.text.trim().isEmpty ? null : _plateController.text.trim(),
            vin: _vinController.text.trim().isEmpty ? null : _vinController.text.trim(),
            token: token,
          );
      await ref.read(vehiclesProvider.notifier).refresh();
      if (mounted) context.go('/vehicles/${vehicle.id}');
    } on ApiException catch (e) {
      setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Araç ekle')),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(20),
          child: Form(
            key: _formKey,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(
                  'Marka/model/motor bilgisi kronik arıza eşleşmesi için kullanılır.',
                  style: Theme.of(context).textTheme.bodySmall,
                ),
                const SizedBox(height: 20),
                VehiclePicker(
                  value: _selection,
                  onChanged: (v) => setState(() => _selection = v),
                  yearRequired: true,
                ),
                const SizedBox(height: 24),
                Text('Araç detayları', style: Theme.of(context).textTheme.titleSmall),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      child: TextFormField(
                        controller: _mileageController,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: 'Kilometre',
                          prefixIcon: Icon(Icons.speed_outlined, size: 20),
                        ),
                        validator: (v) => (v == null || v.isEmpty) ? 'Gerekli' : null,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                TextFormField(
                  controller: _plateController,
                  decoration: const InputDecoration(
                    labelText: 'Plaka (opsiyonel)',
                    prefixIcon: Icon(Icons.confirmation_number_outlined, size: 20),
                  ),
                ),
                const SizedBox(height: 14),
                TextFormField(
                  controller: _vinController,
                  decoration: const InputDecoration(
                    labelText: 'Şasi no (opsiyonel)',
                    prefixIcon: Icon(Icons.qr_code_outlined, size: 20),
                  ),
                ),
                if (_error != null) ...[
                  const SizedBox(height: 12),
                  ErrorBanner(message: _error!),
                ],
                const SizedBox(height: 24),
                AppButton(label: 'Aracı ekle', onPressed: _submit, loading: _loading),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
