import 'package:flutter/material.dart';

import '../../core/theme/app_theme.dart';

/// Tasarimda her ekranda tekrar eden rozet kalibi.
///
/// Iki bicimi var:
///  - [AppBadge]      : kucuk, kose yaricapi 8 -- siddet/durum etiketi
///  - [AppBadge.pill] : hap seklinde -- filtre cipi, secim
///
/// Renk her zaman "arka plan = renk %12 opaklik, metin = rengin kendisi"
/// kalibinda. Bu kalibi tek yerde tutmak, 6 ekranda 6 farkli opaklik
/// degeri kullanilmasini engelliyor.
class AppBadge extends StatelessWidget {
  final String label;
  final Color color;
  final IconData? icon;
  final bool pill;

  /// true ise dolgu yerine cerceve kullanilir (secili olmayan filtre cipi).
  final bool outlined;

  const AppBadge({
    super.key,
    required this.label,
    required this.color,
    this.icon,
    this.pill = false,
    this.outlined = false,
  });

  const AppBadge.pill({
    super.key,
    required this.label,
    required this.color,
    this.icon,
    this.outlined = false,
  }) : pill = true;

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    return Container(
      padding: EdgeInsets.symmetric(
        horizontal: pill ? 14 : 9,
        vertical: pill ? 8 : 5,
      ),
      decoration: BoxDecoration(
        color: outlined ? colors.surfaceMuted : color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(pill ? AppRadius.pill : AppRadius.badge),
        border: Border.all(
          color: outlined ? colors.borderStrong : color.withValues(alpha: 0.35),
        ),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (icon != null) ...[
            Icon(icon, size: 12, color: outlined ? colors.foregroundMuted : color),
            const SizedBox(width: 5),
          ],
          Text(
            label,
            style: TextStyle(
              fontSize: pill ? 12.5 : 11,
              fontWeight: FontWeight.w700,
              color: outlined ? colors.foregroundMuted : color,
            ),
          ),
        ],
      ),
    );
  }
}

/// Kart icindeki ikon kutucugu: 34-38px, kose yaricapi 11-12.
/// Tasarimda liste ogelerinin ve uyari kartlarinin solunda tekrar eder.
class AppIconTile extends StatelessWidget {
  final IconData icon;
  final Color color;
  final double size;

  const AppIconTile({
    super.key,
    required this.icon,
    required this.color,
    this.size = 38,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      width: size,
      height: size,
      alignment: Alignment.center,
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(AppRadius.tile),
      ),
      child: Icon(icon, size: size * 0.45, color: color),
    );
  }
}

/// Bolum ustu etiket: "SAĞLIK PUANI" gibi buyuk harf + genis harf araligi.
class AppOverline extends StatelessWidget {
  final String text;
  final Color? color;

  const AppOverline(this.text, {super.key, this.color});

  @override
  Widget build(BuildContext context) {
    return Text(text.toUpperCase(), style: AppTheme.overline(color: color));
  }
}
