import 'package:flutter/material.dart';
import 'package:flutter_animate/flutter_animate.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/api/api_exception.dart';
import '../../core/data/car_data.dart';
import '../../core/models/chronic_issue.dart';
import '../../core/models/maintenance.dart';
import '../../core/models/vehicle_report.dart';
import '../../core/providers/api_provider.dart';
import '../../core/providers/auth_provider.dart';
import '../../core/theme/app_theme.dart';
import '../../shared/widgets/app_button.dart';
import '../../shared/widgets/autocomplete_field.dart';
import '../../shared/widgets/category_score_bar.dart';
import '../../shared/widgets/error_banner.dart';
import '../../shared/widgets/score_ring.dart';

/// Satin alma oncesi rapor ekrani.
///
/// Rakip uygulamalarin vitrin ekraninin karsiligi: arac bilgisi gir ->
/// cok kategorili rapor + net karar. Farkimiz, raporun tamaminin
/// veritabanindan deterministik uretilmesi (LLM cagrisi yok) -- yani her
/// iddianin arkasinda izlenebilir bir kronik ariza kaydi var.
class VehicleReportScreen extends ConsumerStatefulWidget {
  const VehicleReportScreen({super.key});

  @override
  ConsumerState<VehicleReportScreen> createState() => _VehicleReportScreenState();
}

class _VehicleReportScreenState extends ConsumerState<VehicleReportScreen> {
  String _brand = '';
  String _model = '';
  String _engine = '';
  final _yearController = TextEditingController();
  final _mileageController = TextEditingController();

  bool _loading = false;
  String? _error;
  VehicleReport? _report;
  List<ReportQuery> _history = const [];

  @override
  void initState() {
    super.initState();
    // Giris yapilmissa gecmisi yukle. Hesapsiz kullanicida gecmis yok --
    // sorgu sunucuda kullaniciya bagli tutuluyor.
    WidgetsBinding.instance.addPostFrameCallback((_) => _loadHistory());
  }

  @override
  void dispose() {
    _yearController.dispose();
    _mileageController.dispose();
    super.dispose();
  }

  Future<void> _loadHistory() async {
    final token = ref.read(authProvider).token;
    if (token == null) return;
    try {
      final history = await ref.read(apiClientProvider).reportQueries(token);
      if (mounted) setState(() => _history = history);
    } on ApiException {
      // Gecmis yan bir ozellik -- yuklenemezse ana akisi bozmuyoruz.
    }
  }

  /// Gecmisten bir kayda dokununca formu doldurup raporu YENIDEN hesaplar.
  /// Rapor saklanmiyor cunku deterministik uretiliyor; boylece veritabani
  /// buyudukce eski sorgu da guncel veriyle iyilesir.
  void _rerun(ReportQuery query) {
    setState(() {
      _brand = query.brand;
      _model = query.model;
      _engine = query.engineCode ?? '';
      _yearController.text = query.year?.toString() ?? '';
      _mileageController.text = query.mileageKm?.toString() ?? '';
    });
    _submit();
  }

  Future<void> _deleteQuery(ReportQuery query) async {
    final token = ref.read(authProvider).token;
    if (token == null) return;
    setState(() => _history = _history.where((q) => q.id != query.id).toList());
    try {
      await ref.read(apiClientProvider).deleteReportQuery(query.id, token);
    } on ApiException {
      // Silme basarisizsa listeyi sunucudaki gercek durumla tazele.
      await _loadHistory();
    }
  }

  /// Motor kodu teknik olarak opsiyonel ama rapor kalitesi icin kritik.
  /// Bos birakildiginda engellemek yerine gorunur bir uyari gosteriyoruz --
  /// kullanici motor kodunu bilmiyor olabilir ve onu akistan atmak dogru degil.
  bool get _engineMissing => _engine.trim().isEmpty;

  Future<void> _submit() async {
    if (_brand.trim().isEmpty || _model.trim().isEmpty) {
      setState(() => _error = 'Marka ve model gerekli.');
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final report = await ref.read(apiClientProvider).vehicleReport(
            brand: _brand.trim(),
            model: _model.trim(),
            engineCode: _engine.trim().isEmpty ? null : _engine.trim(),
            year: int.tryParse(_yearController.text.trim()),
            mileageKm: int.tryParse(_mileageController.text.trim()),
            // Token gonderilirse backend sorguyu gecmise kaydeder.
            token: ref.read(authProvider).token,
          );
      if (mounted) setState(() => _report = report);
      await _loadHistory();
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final report = _report;

    return Scaffold(
      appBar: AppBar(title: const Text('Satın alma öncesi rapor')),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(20),
          children: [
            Text(
              'Almayı düşündüğün aracın bilgilerini gir; bilinen kronik arızaları, '
              'sistem bazlı risk skorunu, satıcıya soracağın soruları ve kontrol '
              'listesini tek ekranda gör.',
              style: Theme.of(context).textTheme.bodySmall,
            ).animate().fadeIn(duration: 250.ms),
            const SizedBox(height: 18),

            AutocompleteField(
              label: 'Marka',
              required: true,
              suggestions: carBrands,
              initialValue: _brand,
              onChanged: (v) => setState(() => _brand = v),
            ),
            const SizedBox(height: 12),
            AutocompleteField(
              label: 'Model',
              required: true,
              suggestions: carModels[_brand] ?? allModels,
              initialValue: _model,
              onChanged: (v) => setState(() => _model = v),
            ),
            const SizedBox(height: 12),
            AutocompleteField(
              label: 'Motor / donanım',
              required: true,
              suggestions: engineCodes[_brand] ?? allEngineCodes,
              initialValue: _engine,
              onChanged: (v) => setState(() => _engine = v),
            ),
            if (_engineMissing) ...[
              const SizedBox(height: 8),
              const _EngineHint(),
            ],
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _yearController,
                    keyboardType: TextInputType.number,
                    decoration: const InputDecoration(
                      labelText: 'Model yılı',
                      hintText: '2018',
                    ),
                  ),
                ),
                const SizedBox(width: 12),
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
              ],
            ),
            const SizedBox(height: 16),
            AppButton(
              label: 'Raporu oluştur',
              icon: Icons.assignment_outlined,
              loading: _loading,
              onPressed: _submit,
            ),

            if (_error != null) ...[
              const SizedBox(height: 12),
              ErrorBanner(message: _error!),
            ],

            if (report != null) ...[
              const SizedBox(height: 28),
              _VerdictCard(report: report),
              const SizedBox(height: 20),
              _SectionCard(
                icon: Icons.donut_large_rounded,
                title: 'Sistem bazlı risk',
                subtitle: 'Yüksek puan = bu sistemde bilinen kronik arıza kaydı yok',
                child: Column(
                  children: [
                    for (final category in report.categoryScores)
                      CategoryScoreBar(
                        label: category.label,
                        score: category.score,
                        issueCount: category.issueCount,
                      ),
                  ],
                ),
              ),
              if (report.topRisks.isNotEmpty) ...[
                const SizedBox(height: 14),
                _SectionCard(
                  icon: Icons.warning_amber_rounded,
                  title: 'Öne çıkan riskler',
                  subtitle: 'En çok doğrulanmış kayıtlar',
                  child: Column(
                    children: [
                      for (final issue in report.topRisks) _RiskTile(issue: issue),
                    ],
                  ),
                ),
              ],
              if (report.sellerQuestions.isNotEmpty) ...[
                const SizedBox(height: 14),
                _SectionCard(
                  icon: Icons.help_outline_rounded,
                  title: 'Satıcıya sorulacaklar',
                  subtitle: 'Bu araca özel, kayıtlardan türetildi',
                  child: _BulletList(
                    items: report.sellerQuestions,
                    bullet: Icons.chat_bubble_outline_rounded,
                  ),
                ),
              ],
              if (report.inspectionChecklist.isNotEmpty) ...[
                const SizedBox(height: 14),
                _SectionCard(
                  icon: Icons.checklist_rounded,
                  title: 'Kontrol rehberi',
                  subtitle: 'Muayene ve test sürüşünde bakılacaklar',
                  child: _BulletList(
                    items: report.inspectionChecklist,
                    bullet: Icons.check_circle_outline_rounded,
                  ),
                ),
              ],
              const SizedBox(height: 18),
              _DataSourceNote(report: report),
              const SizedBox(height: 28),
            ],

            if (_history.isNotEmpty) ...[
              const SizedBox(height: 8),
              Row(
                children: [
                  Expanded(
                    child: Text(
                      'Sorgulama geçmişi',
                      style: Theme.of(context).textTheme.titleSmall?.copyWith(
                            fontWeight: FontWeight.w600,
                          ),
                    ),
                  ),
                  Text(
                    '${_history.length} kayıt',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
              ),
              const SizedBox(height: 10),
              for (final query in _history)
                _HistoryTile(
                  query: query,
                  onTap: () => _rerun(query),
                  onDelete: () => _deleteQuery(query),
                ),
              const SizedBox(height: 24),
            ],
          ],
        ),
      ),
    );
  }
}

/// Gecmis kaydi karti. Kaydirarak silinir (Dismissible) -- listede her
/// satira ayri bir cop kutusu ikonu koymaktan daha temiz.
class _HistoryTile extends StatelessWidget {
  final ReportQuery query;
  final VoidCallback onTap;
  final VoidCallback onDelete;

  const _HistoryTile({
    required this.query,
    required this.onTap,
    required this.onDelete,
  });

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    final (label, color) = switch (query.verdict) {
      'alinabilir' => ('Alınabilir', colors.success),
      'pazarlikla_alinir' => ('Pazarlıkla', colors.accent),
      'dikkatli_olun' => ('Dikkat', colors.danger),
      _ => ('Veri yok', colors.foregroundMuted),
    };

    final d = query.createdAt.toLocal();
    final dateText =
        '${d.day.toString().padLeft(2, '0')}.${d.month.toString().padLeft(2, '0')}.${d.year}';

    return Dismissible(
      key: ValueKey(query.id),
      direction: DismissDirection.endToStart,
      onDismissed: (_) => onDelete(),
      background: Container(
        alignment: Alignment.centerRight,
        padding: const EdgeInsets.only(right: 20),
        margin: const EdgeInsets.only(bottom: 10),
        decoration: BoxDecoration(
          color: colors.danger.withOpacity(0.12),
          borderRadius: BorderRadius.circular(12),
        ),
        child: Icon(Icons.delete_outline_rounded, color: colors.danger, size: 20),
      ),
      child: Padding(
        padding: const EdgeInsets.only(bottom: 10),
        child: Card(
          margin: EdgeInsets.zero,
          child: InkWell(
            borderRadius: BorderRadius.circular(12),
            onTap: onTap,
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
              child: Row(
                children: [
                  Container(
                    width: 38,
                    height: 38,
                    alignment: Alignment.center,
                    decoration: BoxDecoration(
                      color: color.withOpacity(0.12),
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: Text(
                      '${query.overallScore}',
                      style: TextStyle(
                        fontWeight: FontWeight.w700,
                        fontSize: 13,
                        color: color,
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          '${query.brand} ${query.model}',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          [
                            if (query.engineCode != null) query.engineCode!,
                            if (query.year != null) '${query.year}',
                            if (query.mileageKm != null) '${query.mileageKm} km',
                          ].join(' · '),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 10),
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      Text(
                        label,
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w600,
                          color: color,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        dateText,
                        style: TextStyle(fontSize: 11, color: colors.foregroundMuted),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// Motor kodu girilmediginde gosterilen uyari. Engelleyici degil,
/// bilgilendirici -- kullaniciyi akistan atmadan dogru davranisa yonlendirir.
class _EngineHint extends StatelessWidget {
  const _EngineHint();

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      decoration: BoxDecoration(
        color: colors.accent.withOpacity(0.10),
        borderRadius: BorderRadius.circular(10),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.info_outline_rounded, size: 16, color: colors.accent),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              'Motor kodunu girmen rapor doğruluğunu belirgin artırır. Aynı modelin '
              '1.6 dizeli ile 2.0 benzinlisi tamamen farklı arızalar yaşar. '
              'Bilmiyorsan ruhsatta yazan motor hacmi/yakıt tipiyle eşleşeni seçebilirsin.',
              style: TextStyle(fontSize: 12, color: colors.foregroundMuted, height: 1.4),
            ),
          ),
        ],
      ),
    );
  }
}

class _VerdictCard extends StatelessWidget {
  final VehicleReport report;

  const _VerdictCard({required this.report});

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;

    final (label, color, icon) = switch (report.verdict) {
      'alinabilir' => ('ALINABİLİR', colors.success, Icons.thumb_up_outlined),
      'pazarlikla_alinir' => ('PAZARLIKLA ALINIR', colors.accent, Icons.handshake_outlined),
      'dikkatli_olun' => ('DİKKATLİ OLUN', colors.danger, Icons.report_problem_outlined),
      _ => ('VERİ YOK', colors.foregroundMuted, Icons.help_outline_rounded),
    };

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                if (report.verdict != 'veri_yok')
                  ScoreRing(score: report.overallScore, size: 66)
                else
                  Icon(icon, size: 44, color: color),
                const SizedBox(width: 16),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                        decoration: BoxDecoration(
                          color: color.withOpacity(0.12),
                          borderRadius: BorderRadius.circular(999),
                        ),
                        child: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(icon, size: 13, color: color),
                            const SizedBox(width: 5),
                            Text(
                              label,
                              style: TextStyle(
                                fontSize: 12,
                                fontWeight: FontWeight.w700,
                                color: color,
                                letterSpacing: 0.3,
                              ),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        [
                          '${report.brand} ${report.model}',
                          if (report.engineCode != null) report.engineCode!,
                          if (report.year != null) '${report.year}',
                        ].join(' · '),
                        style: const TextStyle(fontWeight: FontWeight.w600),
                      ),
                      Text(
                        '${report.knownIssues.length} bilinen kronik arıza kaydı',
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 14),
            Text(
              report.verdictReason,
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(height: 1.45),
            ),
          ],
        ),
      ),
    ).animate().fadeIn(duration: 300.ms).slideY(begin: 0.04, end: 0);
  }
}

class _SectionCard extends StatelessWidget {
  final IconData icon;
  final String title;
  final String subtitle;
  final Widget child;

  const _SectionCard({
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.child,
  });

  @override
  Widget build(BuildContext context) {
    final brand = Theme.of(context).colorScheme.primary;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(icon, size: 18, color: brand),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(title, style: const TextStyle(fontWeight: FontWeight.w600)),
                      Text(subtitle, style: Theme.of(context).textTheme.bodySmall),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),
            child,
          ],
        ),
      ),
    ).animate().fadeIn(duration: 280.ms);
  }
}

class _RiskTile extends StatelessWidget {
  final ChronicIssue issue;

  const _RiskTile({required this.issue});

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    final hasCost = issue.estimatedCostMinTry != null && issue.estimatedCostMaxTry != null;

    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(issue.title, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13)),
          const SizedBox(height: 3),
          Text(
            issue.symptom,
            style: Theme.of(context).textTheme.bodySmall?.copyWith(height: 1.4),
          ),
          const SizedBox(height: 6),
          Row(
            children: [
              if (hasCost)
                Text(
                  '${issue.estimatedCostMinTry!.toStringAsFixed(0)}–'
                  '${issue.estimatedCostMaxTry!.toStringAsFixed(0)} TL',
                  style: TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.w700,
                    color: colors.foregroundMuted,
                  ),
                ),
              if (hasCost) const SizedBox(width: 10),
              Icon(Icons.verified_outlined, size: 12, color: colors.foregroundMuted),
              const SizedBox(width: 4),
              Text(
                '${issue.verificationCount} doğrulama',
                style: TextStyle(fontSize: 11, color: colors.foregroundMuted),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _BulletList extends StatelessWidget {
  final List<String> items;
  final IconData bullet;

  const _BulletList({required this.items, required this.bullet});

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    return Column(
      children: [
        for (final item in items)
          Padding(
            padding: const EdgeInsets.only(bottom: 11),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(bullet, size: 15, color: colors.foregroundMuted),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    item,
                    style: Theme.of(context).textTheme.bodyMedium?.copyWith(height: 1.45),
                  ),
                ),
              ],
            ),
          ),
      ],
    );
  }
}

/// Raporun ne kadar veriye dayandigini durustce gosterir.
///
/// Bunu gostermek bilincli bir tercih: rakiplerin cogu kronik ariza metnini
/// dogrudan LLM'e urettiriyor ve kaynak gostermiyor. "12 kayit, 340 dogrulama"
/// demek ile "yapay zeka boyle diyor" demek arasinda guven farki var.
class _DataSourceNote extends StatelessWidget {
  final VehicleReport report;

  const _DataSourceNote({required this.report});

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    final confidenceText = switch (report.dataConfidence) {
      'high' => 'Bu rapor geniş bir kayıt tabanına dayanıyor.',
      'medium' => 'Bu rapor sınırlı sayıda kayda dayanıyor.',
      _ => 'Bu rapor az sayıda kayda dayanıyor; kesin sonuç olarak okuma.',
    };

    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: colors.surfaceMuted,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.source_outlined, size: 15, color: colors.foregroundMuted),
              const SizedBox(width: 8),
              Text(
                '${report.knownIssues.length} kayıt · ${report.totalVerifications} doğrulama',
                style: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                  color: colors.foregroundMuted,
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            '$confidenceText Bu rapor bir ön bilgilendirmedir ve yetkili '
            'serviste yapılacak fiziksel muayenenin yerini tutmaz.',
            style: TextStyle(fontSize: 11.5, color: colors.foregroundMuted, height: 1.45),
          ),
        ],
      ),
    );
  }
}
