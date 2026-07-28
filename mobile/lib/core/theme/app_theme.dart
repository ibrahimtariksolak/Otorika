import 'package:flutter/material.dart';

/// Web'in birebir ayni renk paleti (bkz. frontend/src/app/globals.css).
/// Degerler oradan aynen kopyalandi -- iki platform da ayni marka
/// kimligini kullansin diye kasitli olarak "farkli ama benzer" degil,
/// tam eslesen hex kodlar tercih edildi.
class AppColors {
  AppColors._();

  // --brand / --brand-strong
  static const brandLight = Color(0xFF0E7490);
  static const brandStrongLight = Color(0xFF0A5568);
  static const brandDark = Color(0xFF22D3EE);
  static const brandStrongDark = Color(0xFF67E8F9);

  // --accent
  static const accentLight = Color(0xFFF59E0B);
  static const accentDark = Color(0xFFFBBF24);

  // --success
  static const successLight = Color(0xFF0F9D63);
  static const successDark = Color(0xFF34D399);

  // --danger
  static const dangerLight = Color(0xFFDC2626);
  static const dangerDark = Color(0xFFF87171);

  // --background / --surface / --surface-muted / --border
  static const backgroundLight = Color(0xFFF7F8FB);
  static const surfaceLight = Color(0xFFFFFFFF);
  static const surfaceMutedLight = Color(0xFFEEF1F6);
  static const borderLight = Color(0xFFE2E6EE);

  static const backgroundDark = Color(0xFF060A14);
  static const surfaceDark = Color(0xFF0D1424);
  static const surfaceMutedDark = Color(0xFF131B2E);
  static const borderDark = Color(0xFF1E2740);

  // --foreground / --foreground-muted
  static const foregroundLight = Color(0xFF0B1220);
  static const foregroundMutedLight = Color(0xFF55607A);
  static const foregroundDark = Color(0xFFEEF2F9);
  static const foregroundMutedDark = Color(0xFF9AA5BD);
}

class AppTheme {
  AppTheme._();

  static ThemeData get light => _build(Brightness.light);
  static ThemeData get dark => _build(Brightness.dark);

  static ThemeData _build(Brightness brightness) {
    final isDark = brightness == Brightness.dark;
    final brand = isDark ? AppColors.brandDark : AppColors.brandLight;
    final brandStrong = isDark ? AppColors.brandStrongDark : AppColors.brandStrongLight;
    final accent = isDark ? AppColors.accentDark : AppColors.accentLight;
    final success = isDark ? AppColors.successDark : AppColors.successLight;
    final danger = isDark ? AppColors.dangerDark : AppColors.dangerLight;
    final background = isDark ? AppColors.backgroundDark : AppColors.backgroundLight;
    final surface = isDark ? AppColors.surfaceDark : AppColors.surfaceLight;
    final surfaceMuted = isDark ? AppColors.surfaceMutedDark : AppColors.surfaceMutedLight;
    final border = isDark ? AppColors.borderDark : AppColors.borderLight;
    final foreground = isDark ? AppColors.foregroundDark : AppColors.foregroundLight;
    final foregroundMuted = isDark ? AppColors.foregroundMutedDark : AppColors.foregroundMutedLight;

    final colorScheme = ColorScheme(
      brightness: brightness,
      primary: brand,
      onPrimary: isDark ? Colors.black : Colors.white,
      secondary: accent,
      onSecondary: Colors.black,
      error: danger,
      onError: Colors.white,
      surface: surface,
      onSurface: foreground,
    );

    return ThemeData(
      useMaterial3: true,
      brightness: brightness,
      colorScheme: colorScheme,
      scaffoldBackgroundColor: background,
      dividerColor: border,
      // Android'in varsayılan zoom/fade geçişi yerine iki platformda da
      // aynı, yumuşak kaydırma geçişini kullan -- web ile mobil arasında
      // tutarlı, "native" hissettiren bir gezinme deneyimi için.
      pageTransitionsTheme: const PageTransitionsTheme(
        builders: {
          TargetPlatform.android: CupertinoPageTransitionsBuilder(),
          TargetPlatform.iOS: CupertinoPageTransitionsBuilder(),
        },
      ),
      appBarTheme: AppBarTheme(
        backgroundColor: background,
        foregroundColor: foreground,
        elevation: 0,
        centerTitle: false,
      ),
      textTheme: Typography.material2021(platform: TargetPlatform.android)
          .black
          .apply(bodyColor: foreground, displayColor: foreground)
          .copyWith(
            bodySmall: TextStyle(color: foregroundMuted, fontSize: 13),
            bodyMedium: TextStyle(color: foreground, fontSize: 14),
          ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: surface,
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: BorderSide(color: border),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: BorderSide(color: border),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: BorderSide(color: brand, width: 1.5),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: BorderSide(color: danger),
        ),
        labelStyle: TextStyle(color: foregroundMuted, fontSize: 13),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: brand,
          foregroundColor: isDark ? Colors.black : Colors.white,
          minimumSize: const Size.fromHeight(48),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
          elevation: 0,
          textStyle: const TextStyle(fontWeight: FontWeight.w600, fontSize: 15),
        ).copyWith(
          overlayColor: WidgetStateProperty.all(brandStrong.withOpacity(0.15)),
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(foregroundColor: brand),
      ),
      cardTheme: CardThemeData(
        color: surface,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: BorderSide(color: border),
        ),
      ),
      extensions: [
        AppSemanticColors(
          border: border,
          surfaceMuted: surfaceMuted,
          foregroundMuted: foregroundMuted,
          brandStrong: brandStrong,
          success: success,
          danger: danger,
          accent: accent,
        ),
      ],
    );
  }
}

/// Tema uzantisi: standart ColorScheme'de karsiligi olmayan (border,
/// surface-muted, foreground-muted, brand-strong) ya da web'deki gibi
/// tema-moduna gore degisen (success, danger, accent) ek semantik renkler
/// icin. danger, ColorScheme.error ile de erisilebilir ama buradan da
/// sunulur ki tum semantik renkler tek yerden (context.appColors) okunsun.
class AppSemanticColors extends ThemeExtension<AppSemanticColors> {
  final Color border;
  final Color surfaceMuted;
  final Color foregroundMuted;
  final Color brandStrong;
  final Color success;
  final Color danger;
  final Color accent;

  const AppSemanticColors({
    required this.border,
    required this.surfaceMuted,
    required this.foregroundMuted,
    required this.brandStrong,
    required this.success,
    required this.danger,
    required this.accent,
  });

  @override
  AppSemanticColors copyWith({
    Color? border,
    Color? surfaceMuted,
    Color? foregroundMuted,
    Color? brandStrong,
    Color? success,
    Color? danger,
    Color? accent,
  }) {
    return AppSemanticColors(
      border: border ?? this.border,
      surfaceMuted: surfaceMuted ?? this.surfaceMuted,
      foregroundMuted: foregroundMuted ?? this.foregroundMuted,
      brandStrong: brandStrong ?? this.brandStrong,
      success: success ?? this.success,
      danger: danger ?? this.danger,
      accent: accent ?? this.accent,
    );
  }

  @override
  AppSemanticColors lerp(ThemeExtension<AppSemanticColors>? other, double t) {
    if (other is! AppSemanticColors) return this;
    return AppSemanticColors(
      border: Color.lerp(border, other.border, t)!,
      surfaceMuted: Color.lerp(surfaceMuted, other.surfaceMuted, t)!,
      foregroundMuted: Color.lerp(foregroundMuted, other.foregroundMuted, t)!,
      brandStrong: Color.lerp(brandStrong, other.brandStrong, t)!,
      success: Color.lerp(success, other.success, t)!,
      danger: Color.lerp(danger, other.danger, t)!,
      accent: Color.lerp(accent, other.accent, t)!,
    );
  }
}

extension AppThemeContext on BuildContext {
  AppSemanticColors get appColors => Theme.of(this).extension<AppSemanticColors>()!;
}
