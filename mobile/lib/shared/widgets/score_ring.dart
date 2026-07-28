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
              trackColor: context.appColors.border,
            ),
            child: child,
          );
        },
        child: Center(
          child: Text(
            '$score',
            style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600),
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

  _ScoreRingPainter({required this.progress, required this.color, required this.trackColor});

  @override
  void paint(Canvas canvas, Size size) {
    final center = size.center(Offset.zero);
    final radius = (size.shortestSide - 6) / 2;
    final trackPaint = Paint()
      ..color = trackColor
      ..style = PaintingStyle.stroke
      ..strokeWidth = 5;
    final progressPaint = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = 5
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
      oldDelegate.progress != progress || oldDelegate.color != color;
}
