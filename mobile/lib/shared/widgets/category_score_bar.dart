import 'package:flutter/material.dart';

import '../../core/theme/app_theme.dart';

/// Kategori bazli risk skoru cubugu (motor 58, sanziman 74, elektrik 100...).
///
/// Skor 0-100 arasidir ve YUKSEK olan IYIdir: 100 = bu sistemde bilinen
/// kronik ariza kaydi yok. Renk esikleri ScoreRing ile ayni tutulmustur
/// (70 ve 40) ki kullanici iki bileseni ayni sekilde okuyabilsin.
class CategoryScoreBar extends StatelessWidget {
  final String label;
  final int score;
  final int issueCount;

  const CategoryScoreBar({
    super.key,
    required this.label,
    required this.score,
    required this.issueCount,
  });

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    final clamped = score.clamp(0, 100);
    final color = clamped >= 70
        ? colors.success
        : clamped >= 40
            ? colors.accent
            : colors.danger;

    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  label,
                  style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
                ),
              ),
              Text(
                issueCount == 0 ? 'kayıt yok' : '$issueCount kayıt',
                style: TextStyle(fontSize: 11, color: colors.foregroundMuted),
              ),
              const SizedBox(width: 10),
              Text(
                '$clamped',
                style: TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w700,
                  color: color,
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          TweenAnimationBuilder<double>(
            tween: Tween(begin: 0, end: clamped / 100),
            duration: const Duration(milliseconds: 650),
            curve: Curves.easeOutCubic,
            builder: (context, value, _) {
              return ClipRRect(
                borderRadius: BorderRadius.circular(999),
                child: LinearProgressIndicator(
                  value: value,
                  minHeight: 7,
                  backgroundColor: colors.border,
                  valueColor: AlwaysStoppedAnimation(color),
                ),
              );
            },
          ),
        ],
      ),
    );
  }
}
