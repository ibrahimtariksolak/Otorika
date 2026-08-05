import 'package:flutter/material.dart';
import 'package:flutter_animate/flutter_animate.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/api/api_exception.dart';
import '../../core/data/car_tree.dart';
import '../../core/models/chronic_issue.dart';
import '../../core/providers/api_provider.dart';
import '../../core/theme/app_theme.dart';
import '../../shared/widgets/app_badge.dart';
import '../../shared/widgets/app_button.dart';
import '../../shared/widgets/autocomplete_field.dart';
import '../../shared/widgets/confirmation_bar.dart';
import '../../shared/widgets/no_data_notice.dart';
import '../../shared/widgets/error_banner.dart';

const _confidenceText = {
  'low': 'Düşük güven',
  'medium': 'Orta güven',
  'high': 'Yüksek güven',
};

/// Web'deki /chronic-issues sayfasinin (frontend/src/app/chronic-issues/page.tsx)
/// mobil karsiligi -- herkese acik, hesap gerektirmez. Iki mod: marka/model
/// filtresiyle arama ya da serbest metin belirti tarifiyle semantik arama.
class ChronicIssuesScreen extends ConsumerStatefulWidget {
  const ChronicIssuesScreen({super.key});

  @override
  ConsumerState<ChronicIssuesScreen> createState() => _ChronicIssuesScreenState();
}

enum _Mode { filter, similar }

class _ChronicIssuesScreenState extends ConsumerState<ChronicIssuesScreen> {
  _Mode _mode = _Mode.filter;

  String _filterBrand = '';
  String _filterModel = '';
  String _filterEngine = '';

  final _descriptionController = TextEditingController();
  String _similarBrand = '';
  String _similarModel = '';
  String _similarEngine = '';

  bool _loading = false;
  String? _error;
  List<ChronicIssue>? _filterResults;
  List<ChronicIssueMatch>? _similarResults;

  @override
  void dispose() {
    _descriptionController.dispose();
    super.dispose();
  }

  Future<void> _submitFilter() async {
    if (_filterBrand.trim().isEmpty || _filterModel.trim().isEmpty) {
      setState(() => _error = 'Marka ve model gerekli.');
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
      _similarResults = null;
    });
    try {
      final results = await ref.read(apiClientProvider).searchChronicIssues(
            brand: _filterBrand.trim(),
            model: _filterModel.trim(),
            engineCode: _filterEngine.trim().isEmpty ? null : _filterEngine.trim(),
          );
      if (mounted) setState(() => _filterResults = results);
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _submitSimilar() async {
    if (_descriptionController.text.trim().isEmpty) {
      setState(() => _error = 'Belirtiyi tarif etmen gerekiyor.');
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
      _filterResults = null;
    });
    try {
      final results = await ref.read(apiClientProvider).similarChronicIssues(
            description: _descriptionController.text.trim(),
            brand: _similarBrand.trim().isEmpty ? null : _similarBrand.trim(),
            model: _similarModel.trim().isEmpty ? null : _similarModel.trim(),
            engineCode: _similarEngine.trim().isEmpty ? null : _similarEngine.trim(),
          );
      if (mounted) setState(() => _similarResults = results);
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Kronik arıza veritabanı')),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(20),
          children: [
            Text(
              'Marka/model bazlı bilinen kronik arızaları ara, ya da yaşadığın belirtiyi '
              'tarif et — semantik arama en yakın kayıtları bulsun.',
              style: Theme.of(context).textTheme.bodySmall,
            ).animate().fadeIn(duration: 250.ms),
            const SizedBox(height: 16),
            _ModeToggle(
              mode: _mode,
              onChanged: (m) => setState(() => _mode = m),
            ).animate().fadeIn(delay: 60.ms, duration: 250.ms),
            const SizedBox(height: 18),
            if (_mode == _Mode.filter) ...[
              AutocompleteField(
                label: 'Marka',
                required: true,
                suggestions: treeBrands,
                initialValue: _filterBrand,
                // Marka degisince ALT seviyeler temizlenir; yoksa
                // "Peugeot 308" secip markayi BMW yapinca model kalirdi.
                onChanged: (v) => setState(() {
                  _filterBrand = v;
                  _filterModel = '';
                  _filterEngine = '';
                }),
              ),
              const SizedBox(height: 12),
              AutocompleteField(
                label: 'Model',
                required: true,
                key: ValueKey('filter-model-$_filterBrand'),
                suggestions: modelsOf(_filterBrand),
                initialValue: _filterModel,
                enabled: _filterBrand.isNotEmpty,
                disabledHint: 'Önce marka seçin',
                onChanged: (v) => setState(() {
                  _filterModel = v;
                  _filterEngine = '';
                }),
              ),
              const SizedBox(height: 12),
              AutocompleteField(
                label: 'Motor / donanım',
                required: true,
                key: ValueKey('filter-engine-$_filterBrand-$_filterModel'),
                suggestions: enginesOf(_filterBrand, _filterModel),
                initialValue: _filterEngine,
                enabled: _filterModel.isNotEmpty,
                disabledHint: 'Önce model seçin',
                onChanged: (v) => setState(() => _filterEngine = v),
              ),
              if (_filterEngine.trim().isEmpty) ...[
                const SizedBox(height: 8),
                const _EngineHint(),
              ],
              const SizedBox(height: 16),
              AppButton(
                label: 'Ara',
                icon: Icons.search_rounded,
                loading: _loading,
                onPressed: _submitFilter,
              ),
            ] else ...[
              Text('Belirti', style: Theme.of(context).textTheme.bodySmall),
              const SizedBox(height: 6),
              TextField(
                controller: _descriptionController,
                maxLines: 3,
                decoration: const InputDecoration(
                  hintText: 'Örn. soğukken motor titreşiyor, rölantide arıza lambası yanıyor',
                ),
              ),
              const SizedBox(height: 12),
              AutocompleteField(
                label: 'Marka (opsiyonel)',
                suggestions: treeBrands,
                initialValue: _similarBrand,
                onChanged: (v) => setState(() {
                  _similarBrand = v;
                  _similarModel = '';
                  _similarEngine = '';
                }),
              ),
              const SizedBox(height: 12),
              AutocompleteField(
                label: 'Model (opsiyonel)',
                key: ValueKey('similar-model-$_similarBrand'),
                suggestions: modelsOf(_similarBrand),
                initialValue: _similarModel,
                enabled: _similarBrand.isNotEmpty,
                disabledHint: 'Önce marka seçin',
                onChanged: (v) => setState(() {
                  _similarModel = v;
                  _similarEngine = '';
                }),
              ),
              const SizedBox(height: 12),
              AutocompleteField(
                label: 'Motor kodu (opsiyonel)',
                key: ValueKey('similar-engine-$_similarBrand-$_similarModel'),
                suggestions: enginesOf(_similarBrand, _similarModel),
                initialValue: _similarEngine,
                enabled: _similarModel.isNotEmpty,
                disabledHint: 'Önce model seçin',
                onChanged: (v) => setState(() => _similarEngine = v),
              ),
              const SizedBox(height: 16),
              AppButton(
                label: 'Benzer ara',
                icon: Icons.auto_awesome_rounded,
                loading: _loading,
                onPressed: _submitSimilar,
              ),
            ],
            if (_error != null) ...[
              const SizedBox(height: 12),
              ErrorBanner(message: _error!),
            ],
            if (_filterResults != null) ...[
              const SizedBox(height: 24),
              if (_filterResults!.isEmpty)
                const NoDataNotice(
                  headline:
                      'Bu marka/model için kayıtlı kronik arıza bulunamadı.',
                )
              else ...[
                Text('${_filterResults!.length} kayıt bulundu',
                    style: Theme.of(context).textTheme.bodySmall),
                const SizedBox(height: 10),
                ..._filterResults!.map((issue) => _IssueCard(issue: issue)),
              ],
            ],
            if (_similarResults != null) ...[
              const SizedBox(height: 24),
              if (_similarResults!.isEmpty)
                const NoDataNotice(
                  headline:
                      'Tarif ettiğin belirtiye benzeyen bir kayıt bulunamadı.',
                )
              else ...[
                Text('${_similarResults!.length} benzer kayıt bulundu',
                    style: Theme.of(context).textTheme.bodySmall),
                const SizedBox(height: 10),
                ..._similarResults!.map(
                  (m) => _IssueCard(issue: m.issue, similarity: m.similarity),
                ),
              ],
            ],
          ],
        ),
      ),
    );
  }
}

/// Motor kodu bos birakildiginda gosterilen bilgilendirme.
///
/// Engelleyici degil: kullanici motor kodunu bilmiyor olabilir ve onu
/// akistan atmak dogru degil. Ama ayni modelin farkli motor versiyonlari
/// tamamen farkli kronik ariza yasadigi icin, girmenin faydasi acikca
/// soylenmeli -- sonuc kalitesini en cok etkileyen tek alan bu.
class _EngineHint extends StatelessWidget {
  const _EngineHint();

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      decoration: BoxDecoration(
        color: colors.accent.withValues(alpha: 0.10),
        borderRadius: BorderRadius.circular(10),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.info_outline_rounded, size: 16, color: colors.accent),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              'Motor/donanım seçersen sonuçlar belirgin isabetli olur — aynı modelin '
              '1.6 dizeli ile 2.0 benzinlisi farklı arızalar yaşar.',
              style: TextStyle(fontSize: 12, color: colors.foregroundMuted, height: 1.4),
            ),
          ),
        ],
      ),
    );
  }
}

class _ModeToggle extends StatelessWidget {
  final _Mode mode;
  final ValueChanged<_Mode> onChanged;

  const _ModeToggle({required this.mode, required this.onChanged});

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    return Container(
      decoration: BoxDecoration(
        color: colors.surfaceMuted,
        borderRadius: BorderRadius.circular(10),
      ),
      padding: const EdgeInsets.all(3),
      child: Row(
        children: [
          Expanded(
            child: _ModeButton(
              label: 'Marka / model ile ara',
              selected: mode == _Mode.filter,
              onTap: () => onChanged(_Mode.filter),
            ),
          ),
          Expanded(
            child: _ModeButton(
              label: 'Belirti tarif et',
              selected: mode == _Mode.similar,
              onTap: () => onChanged(_Mode.similar),
            ),
          ),
        ],
      ),
    );
  }
}

class _ModeButton extends StatelessWidget {
  final String label;
  final bool selected;
  final VoidCallback onTap;

  const _ModeButton({required this.label, required this.selected, required this.onTap});

  @override
  Widget build(BuildContext context) {
    return Material(
      color: selected ? Theme.of(context).colorScheme.surface : Colors.transparent,
      borderRadius: BorderRadius.circular(8),
      child: InkWell(
        borderRadius: BorderRadius.circular(8),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 10),
          child: Text(
            label,
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 13,
              fontWeight: selected ? FontWeight.w600 : FontWeight.w400,
              color: selected ? null : Theme.of(context).textTheme.bodySmall?.color,
            ),
          ),
        ),
      ),
    );
  }
}

class _IssueCard extends StatelessWidget {
  final ChronicIssue issue;
  final double? similarity;

  const _IssueCard({required this.issue, this.similarity});

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    final confText = _confidenceText[issue.confidence] ?? issue.confidence;
    final hasCost = issue.estimatedCostMinTry != null || issue.estimatedCostMaxTry != null;
    // Güven seviyesi de urgency rozetleriyle aynı mantıkla renklendirilir --
    // düşük güven "dikkat", yüksek güven "doğrulanmış" hissi versin.
    final confColor = switch (issue.confidence) {
      'high' => colors.success,
      'medium' => colors.accent,
      'low' => colors.danger,
      _ => colors.foregroundMuted,
    };

    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Tasarimdaki kalip: solda siddet renginde ikon kutucugu,
              // ortada baslik, sagda siddet rozeti.
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  AppIconTile(
                    icon: Icons.warning_amber_rounded,
                    color: confColor,
                    size: 34,
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      issue.title,
                      style: AppTheme.display(15.5, letterSpacing: -0.2, height: 1.35),
                    ),
                  ),
                  const SizedBox(width: 10),
                  AppBadge(label: confText, color: confColor),
                ],
              ),
              const SizedBox(height: 8),
              Text(
                [
                  '${issue.brand} ${issue.model}',
                  if (issue.engineCode != null) issue.engineCode!,
                  if (issue.yearFrom != null)
                    '${issue.yearFrom}-${issue.yearTo ?? 'günümüz'}',
                ].join(' · '),
                style: TextStyle(fontSize: 11.5, color: colors.foregroundDim),
              ),
              if (similarity != null) ...[
                const SizedBox(height: 8),
                AppBadge(
                  label: '%${(similarity! * 100).round()} eşleşme',
                  color: colors.info,
                ),
              ],
              const SizedBox(height: 10),
              RichText(
                text: TextSpan(
                  style: Theme.of(context).textTheme.bodyMedium,
                  children: [
                    const TextSpan(text: 'Belirti: ', style: TextStyle(fontWeight: FontWeight.w600)),
                    TextSpan(text: issue.symptom),
                  ],
                ),
              ),
              const SizedBox(height: 4),
              RichText(
                text: TextSpan(
                  style: Theme.of(context).textTheme.bodyMedium,
                  children: [
                    const TextSpan(
                        text: 'Olası neden: ', style: TextStyle(fontWeight: FontWeight.w600)),
                    TextSpan(text: issue.probableCause),
                  ],
                ),
              ),
              if (hasCost) ...[
                const SizedBox(height: 10),
                // Para tutarlari Space Grotesk ile: tasarimda tum sayisal
                // degerler bu fontta ve negatif harf araligiyla yazilmis.
                Text(
                  '₺${issue.estimatedCostMinTry?.toStringAsFixed(0)} — '
                  '₺${issue.estimatedCostMaxTry?.toStringAsFixed(0)}',
                  style: AppTheme.display(16, letterSpacing: -0.5),
                ),
              ],
              // Topluluk katmaninin giris noktasi: tek dokunusla oy.
              ConfirmationBar(
                issueId: issue.id,
                sourceVerificationCount: issue.verificationCount,
              ),
            ],
          ),
        ),
      ),
    );
  }
}
