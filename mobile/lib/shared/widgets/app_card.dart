import 'package:flutter/material.dart';

import '../../core/theme/app_theme.dart';

/// Web'deki `.card` sinifinin (frontend/src/app/globals.css) mobil
/// karsiligi: duz `surface` dolgusu yerine yukaridan asagiya ince bir
/// degrade (surfaceRaised -> surface) ve tek bir yukselti golgesi.
/// `Card` widget'i yerine bilerek kullanilmiyor -- Material'in kendi
/// elevation'i tek renkli, gri bir golge veriyor; burada golge rengi de
/// zeminden turetiliyor (bkz. AppShadows.md).
class AppCard extends StatelessWidget {
  final Widget child;
  final EdgeInsetsGeometry padding;
  final VoidCallback? onTap;
  final double radius;

  const AppCard({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(16),
    this.onTap,
    this.radius = AppRadius.card,
  });

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    final content = Container(
      padding: padding,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(radius),
        border: Border.all(color: colors.border),
        gradient: const LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: [AppColors.surfaceRaised, AppColors.surface],
        ),
        boxShadow: AppShadows.md,
      ),
      child: child,
    );

    if (onTap == null) return content;

    return ClipRRect(
      borderRadius: BorderRadius.circular(radius),
      child: Material(
        type: MaterialType.transparency,
        child: InkWell(onTap: onTap, child: content),
      ),
    );
  }
}
