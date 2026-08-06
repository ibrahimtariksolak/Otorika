import 'package:flutter/material.dart';
import 'package:flutter_animate/flutter_animate.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/api/api_exception.dart';
import '../../core/models/maintenance.dart';
import '../../core/providers/api_provider.dart';
import '../../core/providers/auth_provider.dart';
import '../../core/theme/app_theme.dart';
import '../../shared/widgets/confirm_dialog.dart';
import '../../shared/widgets/empty_state.dart';
import '../../shared/widgets/error_banner.dart';

/// Bakim / gider gunlugu.
///
/// Yol haritasindaki gerekce: teshis tek seferliktir, bakim kaydi
/// sureklidir -- kullaniciyi uygulamaya geri getiren asil ozellik budur.
/// Ayrica satarken "tam bakim gecmisi" ciktisi uretilebilir.
class MaintenanceScreen extends ConsumerStatefulWidget {
  final String vehicleId;

  const MaintenanceScreen({super.key, required this.vehicleId});

  @override
  ConsumerState<MaintenanceScreen> createState() => _MaintenanceScreenState();
}

class _MaintenanceScreenState extends ConsumerState<MaintenanceScreen> {
  bool _loading = true;
  String? _error;
  List<MaintenanceRecord> _records = const [];
  MaintenanceSummary? _summary;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _load());
  }

  Future<void> _load() async {
    final token = ref.read(authProvider).token;
    if (token == null) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final api = ref.read(apiClientProvider);
      final records = await api.maintenanceRecords(widget.vehicleId, token);
      final summary = await api.maintenanceSummary(widget.vehicleId, token);
      if (mounted) {
        setState(() {
          _records = records;
          _summary = summary;
        });
      }
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _delete(MaintenanceRecord record) async {
    final token = ref.read(authProvider).token;
    if (token == null) return;
    setState(() => _records = _records.where((r) => r.id != record.id).toList());
    try {
      await ref.read(apiClientProvider).deleteMaintenanceRecord(
            vehicleId: widget.vehicleId,
            recordId: record.id,
            token: token,
          );
      await _load();
    } on ApiException {
      await _load();
    }
  }

  /// Kayit ekleme ve duzenleme AYNI formu acar.
  /// [record] null ise ekleme, doluysa duzenleme.
  Future<void> _openForm({MaintenanceRecord? record}) async {
    final saved = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (_) => _MaintenanceForm(
        vehicleId: widget.vehicleId,
        record: record,
      ),
    );
    if (saved == true) await _load();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Bakım geçmişi')),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _openForm,
        icon: const Icon(Icons.add_rounded),
        label: const Text('Kayıt ekle'),
      ),
      body: SafeArea(
        child: _loading && _records.isEmpty
            ? const Center(child: CircularProgressIndicator())
            : RefreshIndicator(
                onRefresh: _load,
                child: ListView(
                  padding: const EdgeInsets.fromLTRB(20, 20, 20, 90),
                  children: [
                    if (_error != null) ...[
                      ErrorBanner(message: _error!),
                      const SizedBox(height: 16),
                    ],
                    if (_summary != null && _summary!.recordCount > 0) ...[
                      _SummaryCard(summary: _summary!),
                      const SizedBox(height: 20),
                    ],
                    if (_records.isEmpty)
                      const EmptyState(
                        icon: Icons.build_outlined,
                        title: 'Henüz bakım kaydı yok',
                        subtitle:
                            'Yapılan bakımları, değişen parçaları ve masrafları ekle. '
                            'Satarken tam bakım geçmişi güçlü bir satış argümanıdır.',
                      )
                    else
                      for (final record in _records)
                        _RecordTile(
                          record: record,
                          onEdit: () => _openForm(record: record),
                          onDelete: () => _delete(record),
                        ),
                  ],
                ),
              ),
      ),
    );
  }
}

class _SummaryCard extends StatelessWidget {
  final MaintenanceSummary summary;

  const _SummaryCard({required this.summary});

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    final last = summary.lastPerformedOn?.toLocal();

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Row(
          children: [
            Expanded(
              child: _Metric(
                label: 'Kayıt',
                value: '${summary.recordCount}',
              ),
            ),
            Container(width: 1, height: 34, color: colors.border),
            Expanded(
              child: _Metric(
                label: 'Toplam gider',
                value: '${summary.totalCostTry.toStringAsFixed(0)} TL',
              ),
            ),
            Container(width: 1, height: 34, color: colors.border),
            Expanded(
              child: _Metric(
                label: 'Son bakım',
                value: last == null
                    ? '—'
                    : '${last.day.toString().padLeft(2, '0')}.${last.month.toString().padLeft(2, '0')}.${last.year % 100}',
              ),
            ),
          ],
        ),
      ),
    ).animate().fadeIn(duration: 280.ms);
  }
}

class _Metric extends StatelessWidget {
  final String label;
  final String value;

  const _Metric({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Text(
          value,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
        ),
        const SizedBox(height: 3),
        Text(label, style: Theme.of(context).textTheme.bodySmall),
      ],
    );
  }
}

class _RecordTile extends StatelessWidget {
  final MaintenanceRecord record;
  final VoidCallback onEdit;
  final VoidCallback onDelete;

  const _RecordTile({
    required this.record,
    required this.onEdit,
    required this.onDelete,
  });

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    final d = record.performedOn.toLocal();
    final dateText =
        '${d.day.toString().padLeft(2, '0')}.${d.month.toString().padLeft(2, '0')}.${d.year}';

    return Dismissible(
      key: ValueKey(record.id),
      direction: DismissDirection.endToStart,
      confirmDismiss: (_) => confirmAction(
        context,
        title: 'Kaydı sil',
        description: '"${record.title}" kaydı silinecek. Bu işlem geri alınamaz.',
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
          // Karta dokunmak duzenlemeyi acar. Ayri bir "duzenle" ikonu
          // koymadik: karti zaten kaydirarak siliyoruz, ucuncu bir kontrol
          // 14 piksellik bir satirda hedefleri birbirine cok yaklastirirdi.
          child: InkWell(
            onTap: onEdit,
            borderRadius: BorderRadius.circular(12),
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        record.title,
                        style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14),
                      ),
                    ),
                    if (record.costTry != null)
                      Text(
                        '${record.costTry!.toStringAsFixed(0)} TL',
                        style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13),
                      ),
                  ],
                ),
                const SizedBox(height: 6),
                Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                      decoration: BoxDecoration(
                        color: Theme.of(context).colorScheme.primary.withValues(alpha: 0.10),
                        borderRadius: BorderRadius.circular(999),
                      ),
                      child: Text(
                        MaintenanceType.label(record.type),
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w600,
                          color: Theme.of(context).colorScheme.primary,
                        ),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Text(
                      [
                        dateText,
                        if (record.mileageKm != null) '${record.mileageKm} km',
                      ].join(' · '),
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ],
                ),
                if (record.serviceName != null || record.notes != null) ...[
                  const SizedBox(height: 8),
                  if (record.serviceName != null)
                    Text(
                      record.serviceName!,
                      style: TextStyle(fontSize: 12, color: colors.foregroundMuted),
                    ),
                  if (record.notes != null)
                    Text(
                      record.notes!,
                      style: TextStyle(
                        fontSize: 12,
                        color: colors.foregroundMuted,
                        height: 1.4,
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// Alt sayfada acilan kayit ekleme/duzenleme formu.
///
/// [record] null ise yeni kayit, doluysa duzenleme.
class _MaintenanceForm extends ConsumerStatefulWidget {
  final String vehicleId;
  final MaintenanceRecord? record;

  const _MaintenanceForm({required this.vehicleId, this.record});

  bool get isEdit => record != null;

  @override
  ConsumerState<_MaintenanceForm> createState() => _MaintenanceFormState();
}

class _MaintenanceFormState extends ConsumerState<_MaintenanceForm> {
  String _type = MaintenanceType.periodic;
  final _titleController = TextEditingController();
  final _mileageController = TextEditingController();
  final _costController = TextEditingController();
  final _serviceController = TextEditingController();
  final _notesController = TextEditingController();
  DateTime _performedOn = DateTime.now();

  bool _saving = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    final record = widget.record;
    if (record == null) return;
    _type = record.type;
    _titleController.text = record.title;
    _performedOn = record.performedOn;
    _mileageController.text = record.mileageKm?.toString() ?? '';
    // Tutar tam sayiysa ".0" gostermek istemiyoruz: 3500.0 degil 3500.
    _costController.text = record.costTry == null
        ? ''
        : (record.costTry! % 1 == 0
            ? record.costTry!.toStringAsFixed(0)
            : record.costTry!.toString());
    _serviceController.text = record.serviceName ?? '';
    _notesController.text = record.notes ?? '';
  }

  @override
  void dispose() {
    _titleController.dispose();
    _mileageController.dispose();
    _costController.dispose();
    _serviceController.dispose();
    _notesController.dispose();
    super.dispose();
  }

  Future<void> _pickDate() async {
    final picked = await showDatePicker(
      context: context,
      initialDate: _performedOn,
      firstDate: DateTime(1980),
      // Gelecek tarihli bakim kaydi anlamsiz -- bugunle sinirliyoruz.
      lastDate: DateTime.now(),
    );
    if (picked != null) setState(() => _performedOn = picked);
  }

  String? _trimmedOrNull(TextEditingController controller) {
    final text = controller.text.trim();
    return text.isEmpty ? null : text;
  }

  int? get _mileage => int.tryParse(_mileageController.text.trim());

  /// Virgullu girisi de kabul eder: Turkce klavyede ondalik ayraci virgul.
  double? get _cost =>
      double.tryParse(_costController.text.trim().replaceAll(',', '.'));

  /// Duzenlemede YALNIZCA degisen alanlari iceren PATCH govdesi.
  ///
  /// Backend `exclude_unset` ile calisiyor; gonderilmeyen alan korunuyor.
  /// Her alani her seferinde gondermek de calisirdi ama o zaman iki cihazdan
  /// ayni kaydi duzenleyen kullanici, dokunmadigi alani da ezerdi.
  Map<String, dynamic> _changedFields(MaintenanceRecord original) {
    final changes = <String, dynamic>{};
    void put(String key, Object? next, Object? current) {
      if (next != current) changes[key] = next;
    }

    put('type', _type, original.type);
    put('title', _titleController.text.trim(), original.title);
    put('mileage_km', _mileage, original.mileageKm);
    put('cost_try', _cost, original.costTry);
    put('service_name', _trimmedOrNull(_serviceController), original.serviceName);
    put('notes', _trimmedOrNull(_notesController), original.notes);

    // Tarih karsilastirmasi GUN bazinda: showDatePicker yerel gece yarisini
    // dondururken sunucudan gelen deger UTC olabilir. DateTime esitligi
    // kullansaydik, kullanici tarihe hic dokunmasa bile her kayitta
    // "degisti" sayilirdi.
    final a = _performedOn;
    final b = original.performedOn;
    if (a.year != b.year || a.month != b.month || a.day != b.day) {
      changes['performed_on'] = a.toIso8601String().split('T').first;
    }
    return changes;
  }

  Future<void> _save() async {
    final token = ref.read(authProvider).token;
    if (token == null) return;
    if (_titleController.text.trim().length < 2) {
      setState(() => _error = 'Başlık gerekli.');
      return;
    }
    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      final api = ref.read(apiClientProvider);
      final record = widget.record;
      if (record != null) {
        final changes = _changedFields(record);
        // Hicbir sey degismediyse istek atmiyoruz.
        if (changes.isNotEmpty) {
          await api.updateMaintenanceRecord(
            vehicleId: widget.vehicleId,
            recordId: record.id,
            changes: changes,
            token: token,
          );
        }
      } else {
        await api.createMaintenanceRecord(
          vehicleId: widget.vehicleId,
          type: _type,
          title: _titleController.text.trim(),
          performedOn: _performedOn,
          mileageKm: _mileage,
          costTry: _cost,
          serviceName: _trimmedOrNull(_serviceController),
          notes: _trimmedOrNull(_notesController),
          token: token,
        );
      }
      if (mounted) Navigator.of(context).pop(true);
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final d = _performedOn;
    final dateText =
        '${d.day.toString().padLeft(2, '0')}.${d.month.toString().padLeft(2, '0')}.${d.year}';

    return Padding(
      // Klavye acildiginda formun ustune binmemesi icin.
      padding: EdgeInsets.only(bottom: MediaQuery.of(context).viewInsets.bottom),
      child: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                widget.isEdit ? 'Bakım kaydını düzenle' : 'Bakım kaydı ekle',
                style: Theme.of(context).textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.w600,
                    ),
              ),
              const SizedBox(height: 16),
              DropdownButtonFormField<String>(
                initialValue: _type,
                decoration: const InputDecoration(labelText: 'Tür'),
                items: [
                  for (final entry in MaintenanceType.labels.entries)
                    DropdownMenuItem(value: entry.key, child: Text(entry.value)),
                ],
                onChanged: (v) => setState(() => _type = v ?? MaintenanceType.periodic),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _titleController,
                decoration: const InputDecoration(
                  labelText: 'Başlık',
                  hintText: 'ör. Yağ ve filtre değişimi',
                ),
              ),
              const SizedBox(height: 12),
              InkWell(
                onTap: _pickDate,
                borderRadius: BorderRadius.circular(10),
                child: InputDecorator(
                  decoration: const InputDecoration(labelText: 'Tarih'),
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(dateText),
                      const Icon(Icons.calendar_today_rounded, size: 16),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _mileageController,
                      keyboardType: TextInputType.number,
                      decoration: const InputDecoration(
                        labelText: 'Kilometre',
                        hintText: '120000',
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: TextField(
                      controller: _costController,
                      keyboardType: const TextInputType.numberWithOptions(decimal: true),
                      decoration: const InputDecoration(
                        labelText: 'Tutar (TL)',
                        hintText: '3500',
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _serviceController,
                decoration: const InputDecoration(
                  labelText: 'Servis (opsiyonel)',
                  hintText: 'ör. Yetkili servis / Ahmet Usta',
                ),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _notesController,
                maxLines: 2,
                decoration: const InputDecoration(
                  labelText: 'Not (opsiyonel)',
                  hintText: 'Değişen parçalar, gözlemler...',
                ),
              ),
              if (_error != null) ...[
                const SizedBox(height: 12),
                ErrorBanner(message: _error!),
              ],
              const SizedBox(height: 18),
              SizedBox(
                width: double.infinity,
                child: FilledButton(
                  onPressed: _saving ? null : _save,
                  child: _saving
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : Text(widget.isEdit ? 'Değişiklikleri kaydet' : 'Kaydet'),
                ),
              ),
              const SizedBox(height: 8),
            ],
          ),
        ),
      ),
    );
  }
}
