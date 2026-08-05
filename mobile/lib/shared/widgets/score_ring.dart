import 'dart:math' as math;
import 'package:flutter/material.dart';

import '../../core/theme/app_theme.dart';

/// Web'deki ScoreRing bileseninin (frontend/src/app/vehicles/[id]/page.tsx
/// icindeki inline SVG) mobil karsiligi -- CustomPainter ile cizilen dairesel
/// ilerleme halkasi, skor esigine gore renk degistirir.
class ScoreRing extends StatelessWidget {
  final int score;
  final double size;

  const ScoreRing({super.key, required this.score, this.size = 64});

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    final color = score >= 70
        ? colors.success
        : score >= 40
            ? colors.accent
            : colors.danger;
    final target = score.clamp(0, 100) / 100;
    // Halka kalinligi boyutla olceklenir: tasarimda 118px halka 11px
    // kalinlikta; kucuk kullanimlarda ayni oran korunuyor.
    final stroke = (size * 0.093).clamp(4.0, 11.0);
    return SizedBox(
      width: size,
      height: size,
      // Ekrana girişte halkanın 0'dan skora doğru dolması -- statik bir
      // sayı yerine sağlık pasaportunun "hesaplanıyor" hissini verir.
      child: TweenAnimationBuilder<double>(
        tween: Tween(begin: 0, end: target),
        duration: const Duration(milliseconds: 700),
        curve: Curves.easeOutCubic,
        builder: (context, progress, child) {
          return CustomPaint(
            painter: _ScoreRingPainter(
              progress: progress,
              color: color,
              // Tasarimda iz rengi duz gri degil, beyazin dusuk opaklikli
              // hali -- yuzey rengi degistiginde de uyumlu kaliyor.
              trackColor: colors.borderStrong,
              stroke: stroke,
            ),
            child: child,
          );
        },
        // Skor Space Grotesk ile: tasarimda tum sayilar bu fontta.
        // "/ 100" alt etiketi yalnizca buyuk kullanimda gosterilir,
        // kucuk halkalarda okunmuyor ve gurultu yapiyor.
        child: Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Text(
                '$score',
                style: AppTheme.display(
                  size * 0.31,
                  letterSpacing: -1,
                  height: 1,
                ),
              ),
              if (size >= 96)
                Padding(
                  padding: const EdgeInsets.only(top: 2),
                  child: Text(
                    '/ 100',
                    style: AppTheme.overline(color: colors.foregroundDim)
                        .copyWith(fontSize: 10),
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}

class _ScoreRingPainter extends CustomPainter {
  final double progress;
  final Color color;
  final Color trackColor;
  final double stroke;

  _ScoreRingPainter({
    required this.progress,
    required this.color,
    required this.trackColor,
    required this.stroke,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final center = size.center(Offset.zero);
    final radius = (size.shortestSide - stroke) / 2;
    final trackPaint = Paint()
      ..color = trackColor
      ..style = PaintingStyle.stroke
      ..strokeWidth = stroke;
    final progressPaint = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = stroke
      ..strokeCap = StrokeCap.round;

    canvas.drawCircle(center, radius, trackPaint);

    final sweep = progress.clamp(0.0, 1.0) * 2 * math.pi;
    canvas.drawArc(
      Rect.fromCircle(center: center, radius: radius),
      -math.pi / 2,
      sweep,
      false,
      progressPaint,
    );
  }

  @override
  bool shouldRepaint(covariant _ScoreRingPainter oldDelegate) =>
      oldDelegate.progress != progress ||
      oldDelegate.color != color ||
      oldDelegate.stroke != stroke;
}
