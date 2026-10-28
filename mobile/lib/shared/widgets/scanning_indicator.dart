import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_animate/flutter_animate.dart';

const _loadingSteps = [
  'Belirtiler analiz ediliyor...',
  'Kronik arıza veritabanı taranıyor...',
  'Benzer kayıtlar karşılaştırılıyor...',
  'Olası nedenler değerlendiriliyor...',
  'Teşhis hazırlanıyor...',
];

/// Teshis beklenirken gosterilen adimli gosterge.
///
/// Zamanlayiciyi kendisi tutar ve dispose'da iptal eder: eskiden her ekran
/// kendi Timer'ini yonetiyordu ve iptal etmeyi unutan ekran, kapandiktan
/// sonra setState cagirip hata veriyordu.
class ScanningIndicator extends StatefulWidget {
  const ScanningIndicator({super.key});

  @override
  State<ScanningIndicator> createState() => _ScanningIndicatorState();
}

class _ScanningIndicatorState extends State<ScanningIndicator> {
  int _stepIndex = 0;
  late final Timer _timer;

  @override
  void initState() {
    super.initState();
    _timer = Timer.periodic(const Duration(milliseconds: 2600), (_) {
      if (!mounted) return;
      setState(() => _stepIndex = (_stepIndex + 1).clamp(0, _loadingSteps.length - 1));
    });
  }

  @override
  void dispose() {
    _timer.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final brand = Theme.of(context).colorScheme.primary;
    return Card(
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 36),
        child: Column(
          children: [
            SizedBox(
              width: 64,
              height: 64,
              child: Stack(
                alignment: Alignment.center,
                children: [
                  Container(
                    decoration: BoxDecoration(
                      color: brand.withValues(alpha: 0.12),
                      shape: BoxShape.circle,
                    ),
                  )
                      .animate(onPlay: (c) => c.repeat())
                      .scale(
                        begin: const Offset(0.7, 0.7),
                        end: const Offset(1.2, 1.2),
                        duration: 1200.ms,
                      )
                      .fadeOut(duration: 1200.ms),
                  Icon(Icons.auto_awesome_rounded, color: brand, size: 26),
                ],
              ),
            ),
            const SizedBox(height: 18),
            Text(
              _loadingSteps[_stepIndex],
              key: ValueKey(_stepIndex),
              style: Theme.of(context).textTheme.bodySmall,
            ).animate().fadeIn(duration: 250.ms),
          ],
        ),
      ),
    );
  }
}
