import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/api/api_exception.dart';
import '../../core/models/vehicle.dart';
import '../../core/providers/api_provider.dart';
import '../../core/providers/auth_provider.dart';
import '../../core/providers/vehicle_draft_provider.dart';
import '../../core/providers/vehicle_provider.dart';
import '../../shared/widgets/app_button.dart';
import '../../shared/widgets/inline_error.dart';
import '../../shared/widgets/vehicle_picker.dart';
import '../../shared/widgets/error_banner.dart';

/// Arac ekleme VE duzenleme ekrani.
///
/// Tek bir ekran olmasi bilincli -- web tarafinda da ortak bir VehicleForm
/// var (frontend/src/components/VehicleForm.tsx) ve ayni gerekceyle: iki
/// ayri kopya olsaydi yil dogrulamasi birine eklenip digerinde unutulabilirdi.
/// Nitekim eskiden ekleme formunda hic yil siniri yoktu ve kullanici 2098
/// girebiliyordu.
///
/// [vehicleId] null ise ekleme, doluysa duzenleme modu.
class VehicleFormScreen extends ConsumerStatefulWidget {
  final String? vehicleId;

  const VehicleFormScreen({super.key, this.vehicleId});

  bool get isEdit => vehicleId != null;

  @override
  ConsumerState<VehicleFormScreen> createState() => _VehicleFormScreenState();
}

class _VehicleFormScreenState extends ConsumerState<VehicleFormScreen> {
  final _formKey = GlobalKey<FormState>();
  VehicleSelection _selection = VehicleSelection(year: DateTime.now().year);
  final _mileageController = TextEditingController(text: '0');
  final _plateController = TextEditingController();
  final _vinController = TextEditingController();

  /// Duzenleme modunda formun ACILIS hâli. Kaydederken bununla karsilastirip
  /// yalnizca DEGISEN alanlari gonderiyoruz -- backend `exclude_unset` ile
  /// calistigi icin gonderilmeyen alan korunur. Her alani her seferinde
  /// gondermek de calisirdi, ama o zaman iki kullanici ayni araci
  /// duzenlediginde biri digerinin dokunmadigi alani da ezerdi.
  Vehicle? _original;

  bool _loadingVehicle = false;
  String? _loadError;
  bool _saving = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    if (widget.isEdit) {
      _loadingVehicle = true;
      WidgetsBinding.instance.addPostFrameCallback((_) => _loadVehicle());
      return;
    }
    // Hizli teshisten gelen taslak varsa formu onunla doldur ve taslagi
    // TUKET: birakilirsa kullanici sonradan baska bir arac eklerken eski
    // degerleri gorurdu. Provider'i build sirasinda degistirmek Riverpod'da
    // hata verdigi icin temizleme bir sonraki kareye birakiliyor.
    final draft = ref.read(vehicleDraftProvider);
    if (draft != null) {
      _selection = VehicleSelection(
        brand: draft.brand,
        model: draft.model,
        engineCode: draft.engineCode ?? '',
        year: draft.year ?? DateTime.now().year,
      );
      if (draft.mileageKm != null) _mileageController.text = draft.mileageKm.toString();
      WidgetsBinding.instance.addPostFrameCallback(
        (_) => ref.read(vehicleDraftProvider.notifier).state = null,
      );
    }
  }

  @override
  void dispose() {
    _mileageController.dispose();
    _plateController.dispose();
    _vinController.dispose();
    super.dispose();
  }

  Future<void> _loadVehicle() async {
    final token = ref.read(authProvider).token;
    if (token == null) return;
    setState(() {
      _loadingVehicle = true;
      _loadError = null;
    });
    try {
      final vehicle =
          await ref.read(apiClientProvider).getVehicle(widget.vehicleId!, token);
      if (!mounted) return;
      setState(() {
        _original = vehicle;
        _selection = VehicleSelection(
          brand: vehicle.brand,
          model: vehicle.model,
          engineCode: vehicle.engineCode ?? '',
          year: vehicle.year,
        );
        _mileageController.text = vehicle.mileageKm.toString();
        _plateController.text = vehicle.plate ?? '';
        _vinController.text = vehicle.vin ?? '';
      });
    } on ApiException catch (e) {
      if (mounted) setState(() => _loadError = e.message);
    } finally {
      if (mounted) setState(() => _loadingVehicle = false);
    }
  }

  String? _trimmedOrNull(String value) {
    final text = value.trim();
    return text.isEmpty ? null : text;
  }

  /// Yalnizca acilistan bu yana DEGISEN alanlari iceren PATCH govdesi.
  Map<String, dynamic> _changedFields(Vehicle original) {
    final changes = <String, dynamic>{};
    void put(String key, Object? next, Object? current) {
      if (next != current) changes[key] = next;
    }

    put('brand', _selection.brand.trim(), original.brand);
    put('model', _selection.model.trim(), original.model);
    put('engine_code', _trimmedOrNull(_selection.engineCode), original.engineCode);
    put('year', _selection.year ?? original.year, original.year);
    put('mileage_km', int.tryParse(_mileageController.text.trim()) ?? original.mileageKm,
        original.mileageKm);
    put('plate', _trimmedOrNull(_plateController.text), original.plate);
    put('vin', _trimmedOrNull(_vinController.text), original.vin);
    return changes;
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
      _saving = true;
      _error = null;
    });
    try {
      final api = ref.read(apiClientProvider);
      String targetId;

      if (widget.isEdit) {
        final original = _original;
        if (original == null) return;
        final changes = _changedFields(original);
        // Hicbir sey degismediyse istek atmiyoruz: bos bir PATCH sunucuya
        // gidip aynen geri donerdi.
        if (changes.isNotEmpty) {
          await api.updateVehicle(
            id: original.id,
            changes: changes,
            token: token,
          );
        }
        targetId = original.id;
      } else {
        final created = await api.createVehicle(
          brand: _selection.brand.trim(),
          model: _selection.model.trim(),
          engineCode: _trimmedOrNull(_selection.engineCode),
          year: _selection.year ?? DateTime.now().year,
          mileageKm: int.tryParse(_mileageController.text.trim()) ?? 0,
          plate: _trimmedOrNull(_plateController.text),
          vin: _trimmedOrNull(_vinController.text),
          token: token,
        );
        targetId = created.id;
      }

      await ref.read(vehiclesProvider.notifier).refresh();
      // Detay ekrani araci onbellekten okuyor; guncel veriyi gostermesi icin
      // saglayiciyi gecersiz kilmak sart.
      ref.invalidate(vehicleByIdProvider(targetId));
      if (mounted) context.go('/vehicles/$targetId');
    } on ApiException catch (e) {
      setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final title = widget.isEdit ? 'Aracı düzenle' : 'Araç ekle';

    if (_loadingVehicle) {
      return Scaffold(
        appBar: AppBar(title: Text(title)),
        body: const Center(child: CircularProgressIndicator()),
      );
    }
    if (_loadError != null) {
      return Scaffold(
        appBar: AppBar(title: Text(title)),
        body: Center(
          child: InlineError(message: _loadError!, onRetry: _loadVehicle),
        ),
      );
    }

    return Scaffold(
      appBar: AppBar(title: Text(title)),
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
                          hintText: 'Kilometre giriniz (ör. 120000)',
                          prefixIcon: Icon(Icons.speed_outlined, size: 20),
                        ),
                        validator: (v) => (v == null || v.trim().isEmpty) ? 'Gerekli' : null,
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
                AppButton(
                  label: widget.isEdit ? 'Değişiklikleri kaydet' : 'Aracı ekle',
                  onPressed: _submit,
                  loading: _saving,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
