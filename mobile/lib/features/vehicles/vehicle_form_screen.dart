import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/api/api_exception.dart';
import '../../core/data/car_data.dart';
import '../../core/providers/api_provider.dart';
import '../../core/providers/auth_provider.dart';
import '../../core/providers/vehicle_provider.dart';
import '../../shared/widgets/app_button.dart';
import '../../shared/widgets/autocomplete_field.dart';
import '../../shared/widgets/error_banner.dart';

class VehicleFormScreen extends ConsumerStatefulWidget {
  const VehicleFormScreen({super.key});

  @override
  ConsumerState<VehicleFormScreen> createState() => _VehicleFormScreenState();
}

class _VehicleFormScreenState extends ConsumerState<VehicleFormScreen> {
  final _formKey = GlobalKey<FormState>();
  String _brand = '';
  String _model = '';
  String _engineCode = '';
  final _yearController = TextEditingController(text: DateTime.now().year.toString());
  final _mileageController = TextEditingController(text: '0');
  final _plateController = TextEditingController();
  final _vinController = TextEditingController();
  bool _loading = false;
  String? _error;

  @override
  void dispose() {
    _yearController.dispose();
    _mileageController.dispose();
    _plateController.dispose();
    _vinController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (_brand.trim().isEmpty || _model.trim().isEmpty) {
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
            brand: _brand.trim(),
            model: _model.trim(),
            engineCode: _engineCode.trim().isEmpty ? null : _engineCode.trim(),
            year: int.tryParse(_yearController.text) ?? DateTime.now().year,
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
                AutocompleteField(
                  label: 'Marka',
                  required: true,
                  suggestions: carBrands,
                  initialValue: _brand,
                  onChanged: (v) => setState(() => _brand = v),
                ),
                const SizedBox(height: 14),
                AutocompleteField(
                  label: 'Model',
                  required: true,
                  suggestions: carModels[_brand] ?? allModels,
                  initialValue: _model,
                  onChanged: (v) => setState(() => _model = v),
                ),
                const SizedBox(height: 14),
                AutocompleteField(
                  label: 'Motor kodu (opsiyonel)',
                  suggestions: engineCodes[_brand] ?? allEngineCodes,
                  initialValue: _engineCode,
                  onChanged: (v) => setState(() => _engineCode = v),
                ),
                const SizedBox(height: 24),
                Text('Araç detayları', style: Theme.of(context).textTheme.titleSmall),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      child: TextFormField(
                        controller: _yearController,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: 'Yıl',
                          prefixIcon: Icon(Icons.event_outlined, size: 20),
                        ),
                        validator: (v) => (v == null || v.isEmpty) ? 'Gerekli' : null,
                      ),
                    ),
                    const SizedBox(width: 12),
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
