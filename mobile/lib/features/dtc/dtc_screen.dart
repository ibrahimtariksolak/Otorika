import 'package:flutter/material.dart';
import 'package:flutter_animate/flutter_animate.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/api/api_exception.dart';
import '../../core/data/car_tree.dart';
import '../../core/models/dtc.dart';
import '../../core/providers/api_provider.dart';
import '../../core/theme/app_theme.dart';
import '../../shared/widgets/app_badge.dart';
import '../../shared/widgets/app_button.dart';
import '../../shared/widgets/autocomplete_field.dart';
import '../../shared/widgets/error_banner.dart';

const _urgencyText = {
  'low': 'Düşük aciliyet',
  'medium': 'Orta aciliyet',
  'high': 'Yüksek aciliyet',
};

/// OBD-II ariza kodu sozlugu.
///
/// Kullanicinin "motordan ses geliyor" tarifi belirsizdir; "P0299" kesindir.
/// Bu ekran, kodu cozup anlamini gosterir ve varsa o araca ait kronik ariza
/// kayitlariyla eslestirir -- yani kod dogrudan "bu araçta bununla ilgili
/// bilinen bir sorun var mi" sorusunun cevabina baglanir.
class DtcScreen extends ConsumerStatefulWidget {
  const DtcScreen({super.key});

  @override
  ConsumerState<DtcScreen> createState() => _DtcScreenState();
}

class _DtcScreenState extends ConsumerState<DtcScreen> {
  final _codeController = TextEditingController();
  String _brand = '';
  String _model = '';

  bool _loading = false;
  String? _error;
  DtcResult? _result;

  @override
  void dispose() {
    _codeController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final code = _codeController.text.trim();
    if (code.isEmpty) {
      setState(() => _error = 'Arıza kodunu gir (ör. P0299).');
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final result = await ref.read(apiClientProvider).lookupDtc(
            code: code,
            brand: _brand.trim().isEmpty ? null : _brand.trim(),
            model: _model.trim().isEmpty ? null : _model.trim(),
          );
      if (mounted) setState(() => _result = result);
    } on ApiException catch (e) {
      if (mounted) {
        setState(() {
          _error = e.message;
          _result = null;
        });
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    final result = _result;

    return Scaffold(
      appBar: AppBar(title: const Text('Arıza kodu sorgula')),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(20),
          children: [
            Text(
              'OBD cihazının okuduğu arıza kodunu gir; ne anlama geldiğini, olası '
              'nedenlerini ve aciliyetini gör. Marka/model de girersen o araçta '
              'bilinen kronik arızalarla eşleştirilir.',
              style: Theme.of(context).textTheme.bodySmall,
            ).animate().fadeIn(duration: 250.ms),
            const SizedBox(height: 18),

            TextField(
              controller: _codeController,
              textCapitalization: TextCapitalization.characters,
              decoration: const InputDecoration(
                labelText: 'Arıza kodu',
                hintText: 'P0299',
              ),
              onSubmitted: (_) => _submit(),
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(
                  child: AutocompleteField(
                    label: 'Marka (opsiyonel)',
                    suggestions: treeBrands,
                    initialValue: _brand,
                    onChanged: (v) => setState(() => _brand = v),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: AutocompleteField(
                    label: 'Model (opsiyonel)',
                    key: ValueKey('dtc-model-$_brand'),
                    suggestions: modelsOf(_brand),
                    enabled: _brand.isNotEmpty,
                    disabledHint: 'Önce marka seçin',
                    initialValue: _model,
                    onChanged: (v) => setState(() => _model = v),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),
            AppButton(
              label: 'Kodu çöz',
              icon: Icons.search_rounded,
              loading: _loading,
              onPressed: _submit,
            ),

            if (_error != null) ...[
              const SizedBox(height: 12),
              ErrorBanner(message: _error!),
            ],

            if (result != null) ...[
              const SizedBox(height: 26),
              _ResultCard(result: result),
              if (result.commonCauses.isNotEmpty) ...[
                const SizedBox(height: 14),
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(18),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Yaygın nedenler',
                          style: TextStyle(fontWeight: FontWeight.w600),
                        ),
                        const SizedBox(height: 12),
                        for (final cause in result.commonCauses)
                          Padding(
                            padding: const EdgeInsets.only(bottom: 9),
                            child: Row(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Icon(
                                  Icons.arrow_right_rounded,
                                  size: 18,
                                  color: colors.foregroundMuted,
                                ),
                                const SizedBox(width: 6),
                                Expanded(
                                  child: Text(
                                    cause,
                                    style: Theme.of(context)
                                        .textTheme
                                        .bodyMedium
                                        ?.copyWith(height: 1.4),
                                  ),
                                ),
                              ],
                            ),
                          ),
                      ],
                    ),
                  ),
                ),
              ],
              if (result.relatedIssues.isNotEmpty) ...[
                const SizedBox(height: 14),
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(18),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Bu araçta ilgili kronik arıza kayıtları',
                          style: TextStyle(fontWeight: FontWeight.w600),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          'Kodun anlamıyla semantik olarak eşleşen kayıtlar',
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                        const SizedBox(height: 14),
                        for (final match in result.relatedIssues)
                          Padding(
                            padding: const EdgeInsets.only(bottom: 14),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  children: [
                                    Expanded(
                                      child: Text(
                                        match.issue.title,
                                        style: const TextStyle(
                                          fontWeight: FontWeight.w600,
                                          fontSize: 13,
                                        ),
                                      ),
                                    ),
                                    if (match.similarity != null)
                                      Text(
                                        '%${(match.similarity! * 100).round()}',
                                        style: TextStyle(
                                          fontSize: 11,
                                          fontWeight: FontWeight.w700,
                                          color: Theme.of(context).colorScheme.primary,
                                        ),
                                      ),
                                  ],
                                ),
                                const SizedBox(height: 3),
                                Text(
                                  match.issue.symptom,
                                  style: Theme.of(context)
                                      .textTheme
                                      .bodySmall
                                      ?.copyWith(height: 1.4),
                                ),
                              ],
                            ),
                          ),
                      ],
                    ),
                  ),
                ),
              ],
              const SizedBox(height: 24),
            ],
          ],
        ),
      ),
    );
  }
}

class _ResultCard extends StatelessWidget {
  final DtcResult result;

  const _ResultCard({required this.result});

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    final urgencyColor = switch (result.urgency) {
      'high' => colors.danger,
      'medium' => colors.accent,
      _ => colors.success,
    };

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // Ariza kodu tasarimin "teknik deger" kalibinda: Space
                // Grotesk, genis harf araligi, marka renginde kutucuk.
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 9),
                  decoration: BoxDecoration(
                    color: Theme.of(context).colorScheme.primary.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(AppRadius.tile),
                  ),
                  child: Text(
                    result.code,
                    style: AppTheme.display(
                      16,
                      weight: FontWeight.w700,
                      letterSpacing: 1.2,
                      color: Theme.of(context).colorScheme.primary,
                    ),
                  ),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        result.title,
                        style: AppTheme.display(15, height: 1.3),
                      ),
                      const SizedBox(height: 6),
                      Wrap(
                        spacing: 6,
                        runSpacing: 5,
                        children: [
                          AppBadge(
                            label: _urgencyText[result.urgency] ?? result.urgency,
                            color: urgencyColor,
                          ),
                          AppBadge(
                            label: result.isGeneric ? 'Jenerik kod' : 'Üreticiye özel',
                            color: colors.foregroundMuted,
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 14),
            Text(
              result.description,
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(height: 1.45),
            ),
            const SizedBox(height: 12),
            Text(
              'Sistem: ${result.systemLabel}\nAlt sistem: ${result.subsystemLabel}',
              style: TextStyle(fontSize: 12, color: colors.foregroundMuted, height: 1.5),
            ),
            // Kodun sozlukte olup olmadigini acikca soyluyoruz: yapisal bir
            // cikarimi kesin bilgi gibi sunmak kullaniciyi yaniltir.
            if (!result.isKnown) ...[
              const SizedBox(height: 12),
              Container(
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
                        'Bu kodun ayrıntılı açıklaması sözlüğümüzde yok. Yukarıdaki '
                        'bilgi, kodun standart yapısından çıkarıldı — kesin anlamı '
                        'için markanın servis dokümanına bakılmalı.',
                        style: TextStyle(
                          fontSize: 12,
                          color: colors.foregroundMuted,
                          height: 1.4,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ],
        ),
      ),
    ).animate().fadeIn(duration: 300.ms).slideY(begin: 0.04, end: 0);
  }
}

// _Chip kaldirildi: ayni gorev artik paylasilan AppBadge bileseninde
// (shared/widgets/app_badge.dart). Rozet kalibinin tek yerde tanimli
// olmasi, ekranlar arasi opaklik/yaricap farklarini engelliyor.
