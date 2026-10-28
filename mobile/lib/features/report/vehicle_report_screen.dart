import 'package:flutter/material.dart';
import 'package:flutter_animate/flutter_animate.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/api/api_exception.dart';
import '../../core/models/chronic_issue.dart';
import '../../core/models/maintenance.dart';
import '../../core/models/vehicle_report.dart';
import '../../core/providers/api_provider.dart';
import '../../core/providers/auth_provider.dart';
import '../../core/theme/app_theme.dart';
import '../../shared/widgets/app_badge.dart';
import '../../shared/widgets/app_button.dart';
import '../../shared/widgets/confirm_dialog.dart';
import '../../shared/widgets/vehicle_picker.dart';
import '../../shared/widgets/error_banner.dart';
import '../../shared/widgets/no_data_notice.dart';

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
  VehicleSelection _selection = const VehicleSelection();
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
      _selection = VehicleSelection(
        brand: query.brand,
        model: query.model,
        engineCode: query.engineCode ?? '',
        year: query.year,
      );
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

  Future<void> _clearHistory() async {
    final count = _history.length;
    final approved = await confirmAction(
      context,
      title: 'Sorgulama geçmişini temizle',
      description: '$count sorgu kaydı silinecek. Bu işlem geri alınamaz.',
      confirmLabel: 'Temizle',
      destructive: true,
    );
    // Onay penceresi acikken kullanici geri gidebilir; setState'ten once
    // ekranin hâlâ ayakta oldugunu dogrulamak gerekir.
    if (!mounted || !approved) return;

    final token = ref.read(authProvider).token;
    if (token == null) return;
    // Iyimser guncelleme: liste hemen bosalir, hata olursa sunucudaki
    // gercek durumla geri yuklenir.
    setState(() => _history = const []);
    try {
      await ref.read(apiClientProvider).clearReportQueries(token);
    } on ApiException {
      await _loadHistory();
    }
  }

  Future<void> _submit() async {
    if (_selection.brand.trim().isEmpty || _selection.model.trim().isEmpty) {
      setState(() => _error = 'Marka ve model gerekli.');
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final report = await ref.read(apiClientProvider).vehicleReport(
            brand: _selection.brand.trim(),
            model: _selection.model.trim(),
            engineCode: _selection.engineCode.trim().isEmpty
                ? null
                : _selection.engineCode.trim(),
            year: _selection.year,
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
              'Almayı düşündüğün aracın bilgilerini gir; bilinen kronik '
              'arızaları, satıcıya soracağın soruları ve muayene kontrol '
              'listesini gör. Puan vermiyoruz — kayıtları olduğu gibi '
              'gösteriyoruz.',
              style: Theme.of(context).textTheme.bodySmall,
            ).animate().fadeIn(duration: 250.ms),
            const SizedBox(height: 18),

            VehiclePicker(
              value: _selection,
              onChanged: (v) => setState(() => _selection = v),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: _mileageController,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(
                labelText: 'Kilometre (opsiyonel)',
                hintText: 'Kilometre giriniz (ör. 120000)',
              ),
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
              _CoverageCard(report: report),
              const SizedBox(height: 20),
              if (report.categorySummaries.isNotEmpty)
                _SectionCard(
                  icon: Icons.donut_large_rounded,
                  title: 'Hangi sistemlerde kayıt var',
                  subtitle: 'Kayıt sayısı — puan değil. '
                      'Güvenlik sistemleri önce listelenir.',
                  child: Column(
                    children: [
                      for (final category in report.categorySummaries)
                        Padding(
                          padding: const EdgeInsets.only(bottom: 10),
                          child: Row(
                            children: [
                              if (category.safetyCritical) ...[
                                Icon(
                                  Icons.warning_amber_rounded,
                                  size: 15,
                                  color: context.appColors.danger,
                                ),
                                const SizedBox(width: 6),
                              ],
                              Expanded(
                                child: Text(
                                  category.label,
                                  style: const TextStyle(fontSize: 13.5),
                                ),
                              ),
                              Text(
                                '${category.issueCount} kayıt',
                                style: TextStyle(
                                  fontSize: 12.5,
                                  color: context.appColors.foregroundMuted,
                                ),
                              ),
                            ],
                          ),
                        ),
                    ],
                  ),
                ),
              if (report.categorySummaries.isNotEmpty) const SizedBox(height: 14),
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
              // Muayene bolumu UC durumlu: veri yok / veri var sapma yok /
              // sapma var. Eskiden ilk ikisi ayni (bolum hic gorunmuyordu).
              const SizedBox(height: 14),
              _InspectionStatsCard(report: report),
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
                  const SizedBox(width: 4),
                  TextButton.icon(
                    onPressed: _clearHistory,
                    icon: const Icon(Icons.delete_sweep_outlined, size: 18),
                    label: const Text('Temizle'),
                    style: TextButton.styleFrom(
                      foregroundColor: context.appColors.danger,
                      visualDensity: VisualDensity.compact,
                    ),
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
    // Rozette artik PUAN degil KAYIT SAYISI var. Guvenlik kategorisinde
    // kayit varsa kirmizi: sayidan bagimsiz olarak dikkat cekmeli.
    final (label, color) = query.issueCount == 0
        ? ('Kayıt yok', colors.foregroundMuted)
        : query.safetyCriticalCount > 0
            ? ('${query.issueCount} kayıt', colors.danger)
            : ('${query.issueCount} kayıt', Theme.of(context).colorScheme.primary);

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
          color: colors.danger.withValues(alpha: 0.12),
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
                      color: color.withValues(alpha: 0.12),
                      borderRadius: BorderRadius.circular(10),
                    ),
                    // Kayit bulunamamis sorguda skor gosterme: 100 yazmak
                    // "temiz arac" izlenimi verirdi, oysa elimizde veri yok.
                    child: Text(
                      query.issueCount == 0 ? '–' : '${query.issueCount}',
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
class _CoverageCard extends StatelessWidget {
  final VehicleReport report;

  const _CoverageCard({required this.report});

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;

    final hasIssues = report.issueCount > 0;
    final brand = Theme.of(context).colorScheme.primary;

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              [
                '${report.brand} ${report.model}',
                if (report.engineCode != null) report.engineCode!,
                if (report.year != null) '${report.year}',
              ].join(' · '),
              style: AppTheme.display(15),
            ),
            const SizedBox(height: 12),
            if (!hasIssues)
              const NoDataNotice()
            else ...[
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  AppBadge.pill(
                    label: '${report.issueCount} kayıt',
                    color: colors.foregroundMuted,
                  ),
                  if (report.engineSpecificCount > 0)
                    AppBadge.pill(
                      label:
                          '${report.engineSpecificCount} tanesi bu motora ait',
                      color: brand,
                    ),
                  if (report.safetyCriticalCount > 0)
                    AppBadge.pill(
                      label: '${report.safetyCriticalCount} tanesi güvenlik '
                          'sistemlerinde',
                      color: colors.danger,
                      icon: Icons.warning_amber_rounded,
                    ),
                ],
              ),
              // Motoru belirtilmemis kayitlari ACIKCA ayiriyoruz: NHTSA
              // verisinin %77'sinde motor kodu yok ve bunlari "senin
              // motorunun sorunu" gibi gostermek yaniltici olurdu.
              if (report.modelWideCount > 0) ...[
                const SizedBox(height: 10),
                Text(
                  '${report.modelWideCount} kayıt motor belirtilmeden '
                  'girilmiş; bunlar bu modelin geneline ait, seçtiğin '
                  'motora özel değil.',
                  style: TextStyle(
                    fontSize: 12,
                    height: 1.45,
                    color: colors.foregroundMuted,
                  ),
                ),
              ],
              const SizedBox(height: 12),
              Text(
                'Bu liste bir puan ya da hüküm değildir. Kayıt sayısı, '
                'aracın ne kadar yaygın olduğuna da bağlıdır — çok satan '
                'bir modelde daha çok bildirim birikir.',
                style: TextStyle(
                  fontSize: 12.5,
                  height: 1.45,
                  color: colors.foregroundMuted,
                ),
              ),
            ],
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
                      Text(title, style: AppTheme.display(15)),
                      const SizedBox(height: 2),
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

/// Zorunlu muayene istatistikleri (UK MOT).
///
/// Kronik ariza kayitlarindan AYRI bir kart olmasi bilincli. Ikisi farkli
/// seyler soyluyor:
///
///   Kronik ariza kaydi  -> "Zincir gerdirici baski yapmiyor, sebebi su."
///                          NEDEN'i anlatir, ne yapacagini soyler.
///   Muayene istatistigi -> "Fren kaynakli kalma orani ortalamanin 1,8 kati."
///                          NEDEN'i soylemez, ama devlet kaydina dayanir.
///
/// Ayni listeye konsalardi kullanici "bu bilgi ne kadar saglam" sorusunu
/// cevaplayamazdi.
///
/// Gosterilen sayi MUTLAK ORAN DEGIL, ortalamaya gore konum. "%18 fren
/// arizasi" tek basina anlamsizdir -- ortalama %12 ise kotu, %25 ise iyidir.
class _InspectionStatsCard extends StatelessWidget {
  final VehicleReport report;

  const _InspectionStatsCard({required this.report});

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;

    if (!report.inspectionDataAvailable) {
      return Container(
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: colors.surfaceMuted,
          borderRadius: BorderRadius.circular(12),
        ),
        child: Text(
          'Bu model için zorunlu muayene istatistiği bulunmuyor. Bu, muayenede '
          'sorun çıkmadığı anlamına gelmez — yalnızca elimizde ölçüm yok.',
          style: TextStyle(fontSize: 12, height: 1.45, color: colors.foregroundMuted),
        ),
      );
    }

    return _SectionCard(
      icon: Icons.verified_outlined,
      title: 'Zorunlu muayene istatistikleri',
      subtitle: 'Aynı yaştaki araçların ortalamasıyla karşılaştırıldı',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (report.inspectionStats.isEmpty)
            const Padding(
              padding: EdgeInsets.only(bottom: 12),
              child: Text(
                'Muayene verisinde hiçbir sistem, aynı yaştaki araçların '
                'ortalamasının belirgin üstünde değil.',
                style: TextStyle(fontSize: 13.5, height: 1.45),
              ),
            ),
          for (final stat in report.inspectionStats)
            Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          stat.componentLabel,
                          style: const TextStyle(
                            fontSize: 13.5,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          '${stat.vehicleAgeYears} yaşındaki araçlar · '
                          '${stat.testCount} muayene · ${stat.dataYear}',
                          style: TextStyle(
                            fontSize: 11,
                            color: colors.foregroundDim,
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 10),
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      Text(
                        '${stat.relativeRisk.toStringAsFixed(1)}× ortalama',
                        style: TextStyle(
                          fontSize: 13,
                          fontWeight: FontWeight.w700,
                          color: colors.danger,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        '%${(stat.failureRate * 100).toStringAsFixed(1)} — '
                        'ortalama %${(stat.baselineRate * 100).toStringAsFixed(1)}',
                        style: TextStyle(
                          fontSize: 11,
                          color: colors.foregroundDim,
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),

          // Kapsam uyarisi. Bu olmadan kullanici, listede motor satiri
          // gormeyince "motorda sorun yok" sanar -- oysa muayene motorun
          // icine hic bakmaz. Olculmemis bir seyi olculmus gibi gostermek,
          // bu projede tekrar tekrar duzelttigimiz hata.
          if (report.inspectionUncovered.isNotEmpty)
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: colors.surfaceMuted,
                borderRadius: BorderRadius.circular(10),
              ),
              child: Text(
                'Bu veri yol güvenliği muayenesinden gelir ve '
                '${report.inspectionUncovered.join(" ile ")} hakkında hiçbir '
                'şey söylemez. Bu sistemlerde sorun olmadığı anlamına gelmez '
                '— ölçülmemiştir.',
                style: TextStyle(
                  fontSize: 11.5,
                  height: 1.45,
                  color: colors.foregroundMuted,
                ),
              ),
            ),

          // OGL v3.0 atfi ZORUNLU.
          for (final source in report.inspectionSources)
            Padding(
              padding: const EdgeInsets.only(top: 8),
              child: Text(
                source,
                style: TextStyle(
                  fontSize: 10.5,
                  height: 1.4,
                  color: colors.foregroundDim,
                ),
              ),
            ),
        ],
      ),
    );
  }
}
