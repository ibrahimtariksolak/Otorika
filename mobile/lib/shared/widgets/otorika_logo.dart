import 'package:flutter/material.dart';

import '../../core/theme/app_theme.dart';

/// Otorika logosu.
///
/// Web'deki SVG ile (docs/brand/wordmark.svg, frontend/src/components/Logo.tsx)
/// AYNI koordinatlardan CustomPainter ile ciziliyor: flutter_svg gibi bir
/// bagimlilik yalnizca tek bir logo icin eklenmedi. SVG degisirse buradaki
/// yollar da degismeli -- iki dosya birlikte guncellenir.
///
/// Murekkep rengi verilebilir (koyu temada krem); kehribar sabittir, logonun
/// kimligi o iki isarette.
class OtorikaWordmark extends StatelessWidget {
  const OtorikaWordmark({super.key, this.height = 16, this.ink = AppColors.foreground});

  final double height;
  final Color ink;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      label: 'Otorika',
      image: true,
      child: CustomPaint(
        size: Size(height * 8.1, height),
        painter: _WordmarkPainter(ink),
      ),
    );
  }
}

class _WordmarkPainter extends CustomPainter {
  _WordmarkPainter(this.ink);

  final Color ink;
  static const _mark = AppColors.logoMark;

  @override
  void paint(Canvas canvas, Size size) {
    final s = size.height / 100;
    canvas.save();
    canvas.scale(s);
    canvas.clipRect(const Rect.fromLTWH(0, 0, 810, 100));

    final stroke = Paint()
      ..color = ink
      ..style = PaintingStyle.stroke
      ..strokeWidth = 23
      ..strokeCap = StrokeCap.butt
      ..strokeJoin = StrokeJoin.miter;

    // O (ortasi kehribar cizgiyle kesik): ust ve alt yarisi ayri kirpilarak.
    final o1 = RRect.fromRectAndRadius(
      const Rect.fromLTWH(11.5, 11, 99, 78),
      const Radius.circular(24),
    );
    for (final band in const [Rect.fromLTWH(0, 0, 130, 40), Rect.fromLTWH(0, 60, 130, 40)]) {
      canvas.save();
      canvas.clipRect(band);
      canvas.drawRRect(o1, stroke);
      canvas.restore();
    }

    // T
    canvas.drawPath(
      Path()
        ..moveTo(137, 11)
        ..lineTo(251, 11)
        ..moveTo(194, 0)
        ..lineTo(194, 100),
      stroke,
    );

    // O
    canvas.drawRRect(
      RRect.fromRectAndRadius(const Rect.fromLTWH(271.5, 11, 97, 78), const Radius.circular(24)),
      stroke,
    );

    // R
    canvas.drawPath(
      Path()
        ..moveTo(420, 100)
        ..lineTo(420, 11)
        ..lineTo(488, 11)
        ..arcToPoint(const Offset(488, 55), radius: const Radius.circular(22))
        ..lineTo(420, 55)
        ..moveTo(474, 55)
        ..lineTo(514, 100),
      stroke,
    );

    // I
    canvas.drawPath(Path()..moveTo(562, 0)..lineTo(562, 100), stroke);

    // K ve A (SVG'deki translate(-35 0) uygulanmis halde)
    canvas.drawPath(
      Path()
        ..moveTo(611, 0)
        ..lineTo(611, 100)
        ..moveTo(621, 54)
        ..lineTo(673, -2)
        ..moveTo(635, 44)
        ..lineTo(681, 102),
      stroke,
    );
    canvas.drawPath(
      Path()
        ..moveTo(687, 104)
        ..lineTo(729, 11)
        ..lineTo(765, 11)
        ..lineTo(807, 104),
      Paint()
        ..color = ink
        ..style = PaintingStyle.stroke
        ..strokeWidth = 23
        ..strokeJoin = StrokeJoin.round,
    );

    final fill = Paint()..color = _mark;
    canvas.drawRect(const Rect.fromLTWH(0, 47, 122, 6), fill);
    canvas.drawPath(
      Path()
        ..moveTo(747, 64)
        ..lineTo(768, 100)
        ..lineTo(726, 100)
        ..close(),
      fill,
    );
    canvas.restore();
  }

  @override
  bool shouldRepaint(covariant _WordmarkPainter old) => old.ink != ink;
}
