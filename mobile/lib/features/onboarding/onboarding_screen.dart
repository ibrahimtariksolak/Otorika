import 'package:flutter/material.dart';
import 'package:flutter_animate/flutter_animate.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/providers/onboarding_provider.dart';
import '../../core/theme/app_theme.dart';
import '../../shared/widgets/app_button.dart';

/// Tek bir tanitim slaydinin icerigi.
///
/// Metinler bilerek URUNUN NE YAPTIGINI anlatiyor, ne kadar iyi oldugunu
/// degil. Kullanici bu ekranda "ne ise yarar" sorusunun cevabini ariyor;
/// pazarlama cumleleri o cevabi geciktirir ve atlanma orani artar.
class _Slide {
  final IconData icon;
  final String title;
  final String body;

  const _Slide({required this.icon, required this.title, required this.body});
}

const List<_Slide> _slides = [
  _Slide(
    icon: Icons.assignment_outlined,
    title: 'Almadan önce öğren',
    body:
        'Marka, model ve motor bilgisini gir; o araçta bilinen kronik '
        'arızaları sistemlere ayrılmış hâlde, kaçının senin motoruna ait '
        'olduğunu ve satıcıya soracağın soruları tek ekranda gör.',
  ),
  _Slide(
    icon: Icons.search_rounded,
    title: 'Binlerce kayıtlı arıza',
    body:
        'Veritabanı; ABD resmî şikayet kayıtları, Birleşik Krallık zorunlu '
        'muayene istatistikleri ve kullanıcı bildirimlerinden beslenir. '
        'Her kaydın kaynağı görünür.',
  ),
  _Slide(
    icon: Icons.qr_code_scanner_rounded,
    title: 'Arıza kodunu çöz',
    body:
        'OBD cihazının okuduğu P0299 gibi kodların ne anlama geldiğini, '
        'aciliyetini ve olası nedenlerini Türkçe olarak öğren.',
  ),
  _Slide(
    icon: Icons.build_outlined,
    title: 'Aracını takip et',
    body:
        'Bakımları ve masrafları kaydet, arıza belirtini tarif edip teşhis '
        'al. Satarken eksiksiz bir bakım geçmişi çıkar.',
  ),
];

/// Uygulama tanitimi -- ilk acilista bir kez gosterilir.
///
/// ATLANABILIR olmasi bilincli: geri donen bir kullaniciyi ya da uygulamayi
/// zaten tanıyan birini dort ekran boyunca bekletmek, ilk izlenimi
/// bozmanin en kolay yolu. "Atla" her slaytta erisilebilir.
class OnboardingScreen extends ConsumerStatefulWidget {
  const OnboardingScreen({super.key});

  @override
  ConsumerState<OnboardingScreen> createState() => _OnboardingScreenState();
}

class _OnboardingScreenState extends ConsumerState<OnboardingScreen> {
  final _controller = PageController();
  int _index = 0;

  bool get _isLast => _index == _slides.length - 1;

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  /// Tanitimi tamamlar: bir daha gosterilmemesi icin isaretler ve ana
  /// ekrana gecer.
  ///
  /// Isaretleme BEKLENIR (await): yazma basarisiz olursa kullanici ana
  /// ekrana gitmemeli, cunku bir sonraki acilista tanitim yine cikardi ve
  /// bu sessiz bir tutarsizlik olurdu.
  Future<void> _finish() async {
    await ref.read(onboardingProvider.notifier).complete();
    if (mounted) context.go('/home');
  }

  void _next() {
    if (_isLast) {
      _finish();
      return;
    }
    _controller.nextPage(
      duration: const Duration(milliseconds: 260),
      curve: Curves.easeOut,
    );
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    // Marka vurgusu tema uzantisinda degil colorScheme'de tutuluyor
    // (bkz. app_theme.dart AppSemanticColors basligindaki not).
    final brand = Theme.of(context).colorScheme.primary;

    return Scaffold(
      body: SafeArea(
        child: Column(
          children: [
            // "Atla" her slaytta gorunur; son slaytta gizlenir cunku orada
            // birincil buton zaten ayni yere goturuyor.
            Align(
              alignment: Alignment.centerRight,
              child: AnimatedOpacity(
                opacity: _isLast ? 0 : 1,
                duration: const Duration(milliseconds: 180),
                child: TextButton(
                  onPressed: _isLast ? null : _finish,
                  child: const Text('Atla'),
                ),
              ),
            ),

            Expanded(
              child: PageView.builder(
                controller: _controller,
                itemCount: _slides.length,
                onPageChanged: (value) => setState(() => _index = value),
                itemBuilder: (context, index) {
                  final slide = _slides[index];
                  return Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 32),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Container(
                          width: 96,
                          height: 96,
                          decoration: BoxDecoration(
                            gradient: LinearGradient(
                              begin: Alignment.topLeft,
                              end: Alignment.bottomRight,
                              colors: [
                                brand.withValues(alpha: 0.25),
                                brand.withValues(alpha: 0.05),
                              ],
                            ),
                            borderRadius: BorderRadius.circular(28),
                            border: Border.all(color: brand.withValues(alpha: 0.15)),
                          ),
                          child: Icon(slide.icon, size: 44, color: brand),
                        ).animate().fadeIn(duration: 320.ms).scale(
                              begin: const Offset(0.92, 0.92),
                              end: const Offset(1, 1),
                            ),
                        const SizedBox(height: 32),
                        Text(
                          slide.title,
                          textAlign: TextAlign.center,
                          style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                                fontWeight: FontWeight.w700,
                              ),
                        ).animate().fadeIn(
                              duration: 320.ms,
                              delay: 60.ms,
                            ),
                        const SizedBox(height: 14),
                        Text(
                          slide.body,
                          textAlign: TextAlign.center,
                          style: TextStyle(
                            fontSize: 14.5,
                            height: 1.55,
                            color: colors.foregroundMuted,
                          ),
                        ).animate().fadeIn(
                              duration: 320.ms,
                              delay: 120.ms,
                            ),
                      ],
                    ),
                  );
                },
              ),
            ),

            // Sayfa gostergesi
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: List.generate(_slides.length, (i) {
                final active = i == _index;
                return AnimatedContainer(
                  duration: const Duration(milliseconds: 220),
                  margin: const EdgeInsets.symmetric(horizontal: 4),
                  width: active ? 22 : 7,
                  height: 7,
                  decoration: BoxDecoration(
                    color: active ? brand : colors.borderStrong,
                    borderRadius: BorderRadius.circular(999),
                    boxShadow: active ? AppShadows.glow : null,
                  ),
                );
              }),
            ),

            Padding(
              padding: const EdgeInsets.fromLTRB(24, 28, 24, 20),
              child: AppButton(
                // Son slaytta metin degisiyor: kullanici bir sonraki adimin
                // ne oldugunu butondan anlamali.
                label: _isLast ? 'Ücretsiz başla' : 'Devam',
                onPressed: _next,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
