import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_animate/flutter_animate.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/api/api_exception.dart';
import '../../core/models/quick_diagnosis.dart';
import '../../core/providers/api_provider.dart';
import '../../core/providers/auth_provider.dart';
import '../../core/providers/vehicle_draft_provider.dart';
import '../../shared/widgets/app_button.dart';
import '../../shared/widgets/diagnosis_result_body.dart';
import '../../shared/widgets/error_banner.dart';
import '../../shared/widgets/scanning_indicator.dart';
import '../../shared/widgets/vehicle_picker.dart';

/// Garaja arac eklemeden, girissiz teshis.
///
/// Teshisi denemek icin once hesap acip arac kaydetmek gerekiyordu; urunun
/// en cok merak edilen ozelliginin onunde iki form vardi. Satin alma
/// oncesi rapor zaten bu deseni kullaniyor: once deger, sonra (istege
/// bagli) hesap. Hesap daveti sonucun ALTINDA.
///
/// Sonuc saklanmaz -- ne teshis ne kullanicinin metni -- ve ekranda bu
/// acikca soyleniyor.
class QuickDiagnosisScreen extends ConsumerStatefulWidget {
  const QuickDiagnosisScreen({super.key});

  @override
  ConsumerState<QuickDiagnosisScreen> createState() => _QuickDiagnosisScreenState();
}

class _QuickDiagnosisScreenState extends ConsumerState<QuickDiagnosisScreen> {
  VehicleSelection _selection = const VehicleSelection();
  final _mileageController = TextEditingController();
  final _descriptionController = TextEditingController();
  bool _loading = false;
  String? _error;
  QuickDiagnosisResult? _result;
  // Sonuc, gonderildigi andaki aracla birlikte tutulur: kullanici sonucu
  // okurken secimi degistirirse davet yanlis araca isaret etmemeli.
  VehicleDraft? _submitted;

  @override
  void dispose() {
    _mileageController.dispose();
    _descriptionController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final brand = _selection.brand.trim();
    final model = _selection.model.trim();
    final description = _descriptionController.text.trim();
    if (brand.isEmpty || model.isEmpty) {
      setState(() => _error = 'Marka ve model gerekli.');
      return;
    }
    if (description.length < 10) {
      setState(() => _error = 'Belirtiyi biraz daha detaylı tarif edebilir misin?');
      return;
    }
    final draft = VehicleDraft(
      brand: brand,
      model: model,
      engineCode: _selection.engineCode.trim().isEmpty ? null : _selection.engineCode.trim(),
      year: _selection.year,
      mileageKm: int.tryParse(_mileageController.text.trim()),
    );

    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final result = await ref.read(apiClientProvider).quickDiagnosis(
            brand: draft.brand,
            model: draft.model,
            engineCode: draft.engineCode,
            year: draft.year,
            mileageKm: draft.mileageKm,
            userDescription: description,
          );
      if (!mounted) return;
      setState(() {
        _result = result;
        _submitted = draft;
        _loading = false;
      });
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() {
        _error = e.message;
        _loading = false;
      });
    }
  }

  void _startOver() {
    setState(() {
      _result = null;
      _submitted = null;
      _descriptionController.clear();
    });
  }

  void _addToGarage() {
    ref.read(vehicleDraftProvider.notifier).state = _submitted;
    final isAuthenticated = ref.read(authProvider).isAuthenticated;
    // Giris yoksa kayda gider; router oturum acilinca taslagi gorup
    // dogrudan arac formuna yonlendirir (bkz. app_router.dart).
    context.push(isAuthenticated ? '/vehicles/new' : '/register');
  }

  @override
  Widget build(BuildContext context) {
    final isAuthenticated = ref.watch(authProvider).isAuthenticated;

    return Scaffold(
      appBar: AppBar(title: const Text('Hızlı teşhis')),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                'Aracını seç, yaşadığın belirtiyi tarif et; kronik arıza veritabanıyla '
                'karşılaştırılmış bir ön teşhis al. Hesap ve garaj gerekmez.',
                style: Theme.of(context).textTheme.bodySmall,
              ),
              const SizedBox(height: 20),
              if (_loading)
                const ScanningIndicator()
              else if (_result != null && _submitted != null) ...[
                _SubmittedCard(
                  draft: _submitted!,
                  description: _descriptionController.text.trim(),
                ),
                const SizedBox(height: 16),
                DiagnosisResultBody(result: _result!, onRetry: _startOver, onNew: _startOver),
                if (_result!.status == 'completed') ...[
                  const SizedBox(height: 16),
                  _GarageInvite(isAuthenticated: isAuthenticated, onTap: _addToGarage)
                      .animate()
                      .fadeIn(delay: 200.ms, duration: 250.ms),
                ],
              ] else ...[
                VehiclePicker(
                  value: _selection,
                  onChanged: (v) => setState(() => _selection = v),
                ),
                const SizedBox(height: 14),
                TextField(
                  controller: _mileageController,
                  keyboardType: TextInputType.number,
                  inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                  decoration: const InputDecoration(
                    labelText: 'Kilometre (opsiyonel)',
                    hintText: 'ör. 120000',
                  ),
                ),
                const SizedBox(height: 14),
                TextField(
                  controller: _descriptionController,
                  maxLines: 5,
                  maxLength: 5000,
                  decoration: const InputDecoration(
                    labelText: 'Belirti',
                    hintText: 'Örn. soğuk havada motor titriyor, rölantide arıza lambası '
                        'yanıp sönüyor, hızlanırken gecikme oluyor...',
                    alignLabelWithHint: true,
                  ),
                ),
                if (_error != null) ...[
                  const SizedBox(height: 10),
                  ErrorBanner(message: _error!),
                ],
                const SizedBox(height: 18),
                AppButton(
                  label: 'Teşhis al',
                  icon: Icons.auto_awesome_rounded,
                  onPressed: _submit,
                  loading: _loading,
                ),
                const SizedBox(height: 12),
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Icon(Icons.shield_outlined,
                        size: 14, color: Theme.of(context).textTheme.bodySmall?.color),
                    const SizedBox(width: 6),
                    Expanded(
                      child: Text(
                        'Yazdığın metin kaydedilmez. Telefon, plaka, e-posta gibi bilgiler '
                        'yapay zekâya gönderilmeden önce maskelenir.',
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                    ),
                  ],
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

class _SubmittedCard extends StatelessWidget {
  final VehicleDraft draft;
  final String description;

  const _SubmittedCard({required this.draft, required this.description});

  @override
  Widget build(BuildContext context) {
    final vehicle = [draft.brand, draft.model, draft.engineCode, draft.year?.toString()]
        .whereType<String>()
        .where((s) => s.isNotEmpty)
        .join(' · ');
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(vehicle, style: Theme.of(context).textTheme.bodySmall),
            const SizedBox(height: 6),
            Text(description),
          ],
        ),
      ),
    ).animate().fadeIn(duration: 250.ms);
  }
}

class _GarageInvite extends StatelessWidget {
  final bool isAuthenticated;
  final VoidCallback onTap;

  const _GarageInvite({required this.isAuthenticated, required this.onTap});

  @override
  Widget build(BuildContext context) {
    final brand = Theme.of(context).colorScheme.primary;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Icon(Icons.directions_car_filled_rounded, color: brand),
                const SizedBox(width: 10),
                Text('Bu aracı garajına ekle',
                    style: Theme.of(context)
                        .textTheme
                        .titleSmall
                        ?.copyWith(fontWeight: FontWeight.w600)),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              'Bu sonuç kaydedilmedi; ekrandan çıkınca kaybolur. Garajına eklersen teşhis '
              'geçmişin, bakım kayıtların ve aracın bilinen arızaları tek yerde durur.',
              style: Theme.of(context).textTheme.bodySmall,
            ),
            const SizedBox(height: 14),
            AppButton(
              label: isAuthenticated ? 'Garajına ekle' : 'Ücretsiz hesap aç',
              icon: Icons.add_rounded,
              onPressed: onTap,
            ),
          ],
        ),
      ),
    );
  }
}
