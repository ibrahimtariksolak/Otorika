import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

/// Otorika mobil tasarim dili.
///
/// Kaynak: "Otorika Mobil" tasarim dosyasi (390x844 dp, Material 3).
/// Tek KOYU tema uzerine kurulu -- acik tema bilincli olarak yok. Tasarimin
/// acik tema karsiligi olmadigi icin turetilmis bir acik tema, tasarimla
/// birebir olmayan bir yorum olurdu; iki farkli dilin bakimi yerine tek
/// dogru dili tutuyoruz (bkz. main.dart, themeMode: dark).
///
/// Kimlik: cinko yuzeyler uzerinde neon zumrut vurgu. Sayilar ve basliklar
/// Space Grotesk (dar, teknik), govde metni Manrope (yuksek okunurluk).
class AppColors {
  AppColors._();

  // --- Zemin ve yuzeyler ---
  /// Ekran zemini.
  static const background = Color(0xFF0B0F14);

  /// Kartlar, liste ogeleri.
  static const surface = Color(0xFF111820);

  /// Yukseltilmis yuzey: girdi alanlari, cipler, secim hapleri.
  static const surfaceRaised = Color(0xFF141C23);

  /// Ikon kutucuklari ve iskelet (skeleton) taban rengi.
  static const surfaceSunken = Color(0xFF171F27);

  /// Ust/alt cubuk gibi kenar yuzeyleri.
  static const surfaceEdge = Color(0xFF0D1318);

  // --- Vurgu ---
  /// Marka vurgusu: neon zumrut.
  static const accent = Color(0xFF00E3A0);
  static const accentBright = Color(0xFF5CFFD0);
  static const accentDeep = Color(0xFF00C2C7);

  /// Vurgu uzerine gelen metin/ikon rengi. Beyaz DEGIL: neon zumrut
  /// uzerinde beyaz metin okunmuyor, tasarimda koyu yesil-siyah kullanilmis.
  static const onAccent = Color(0xFF04120D);

  // --- Semantik ---
  static const info = Color(0xFF3DA5FF);
  static const warning = Color(0xFFFFB020);
  static const danger = Color(0xFFFF5C5C);

  /// success ayri bir renk degil: tasarimda "iyi" durum da marka vurgusuyla
  /// gosteriliyor. Ayri bir yesil eklemek iki farkli yesil demek olurdu.
  static const success = accent;

  // --- Metin ---
  static const foreground = Color(0xFFE8EEF2);
  static const foregroundSecondary = Color(0xFFA9B7C2);
  static const foregroundMuted = Color(0xFF8A99A6);
  static const foregroundDim = Color(0xFF6E7D89);
  static const foregroundFaint = Color(0xFF5E6C78);

  // --- Cizgiler ---
  /// Tasarimda kenarliklar beyazin dusuk opaklikli hali; duz gri bir cizgi
  /// degil. Bu, yuzey rengi degistiginde kenarligin da uyum saglamasini
  /// sagliyor.
  static const border = Color(0x0FFFFFFF); // rgba(255,255,255,.06)
  static const borderStrong = Color(0x14FFFFFF); // rgba(255,255,255,.08)
}

/// Tasarimdaki kose yaricaplari. Rastgele degerler yerine tek yerden
/// okunmasi, ekranlar arasi tutarliligi garanti eder.
class AppRadius {
  AppRadius._();

  /// Hap/rozet.
  static const pill = 999.0;

  /// One cikan kart (saglik puani gibi).
  static const hero = 26.0;

  /// Standart kart.
  static const card = 20.0;

  /// Girdi alani, arama cubugu, liste ogesi.
  static const field = 16.0;

  /// Ikon kutucugu.
  static const tile = 12.0;

  /// Kucuk rozet.
  static const badge = 8.0;
}

/// Golge/parlama olcegi -- web'deki globals.css'te ayni isimlerle
/// (--elevation-sm/md/lg, --glow-brand/--glow-brand-lg) tanimli tokenlarin
/// birebir karsiligi. Duz #000 golgesi koyu yuzeyde ya gorunmuyor ya da
/// lekeli duruyordu; her kademe bir oncekinden daha yayilmis ve daha
/// soluk (bkz. web tarafinin ayni gerekcesi).
class AppShadows {
  AppShadows._();

  static List<BoxShadow> get sm => [
        BoxShadow(
          color: Colors.black.withValues(alpha: 0.4),
          blurRadius: 2,
          offset: const Offset(0, 1),
        ),
      ];

  static List<BoxShadow> get md => [
        BoxShadow(
          color: Colors.black.withValues(alpha: 0.45),
          blurRadius: 16,
          offset: const Offset(0, 6),
          spreadRadius: -4,
        ),
        BoxShadow(
          color: Colors.black.withValues(alpha: 0.35),
          blurRadius: 6,
          offset: const Offset(0, 2),
          spreadRadius: -2,
        ),
      ];

  static List<BoxShadow> get lg => [
        BoxShadow(
          color: Colors.black.withValues(alpha: 0.55),
          blurRadius: 40,
          offset: const Offset(0, 20),
          spreadRadius: -12,
        ),
        BoxShadow(
          color: Colors.black.withValues(alpha: 0.4),
          blurRadius: 16,
          offset: const Offset(0, 8),
          spreadRadius: -8,
        ),
      ];

  /// Marka rengiyle parlama: birincil eylemler ve aktif durumlar icin.
  static List<BoxShadow> get glow => [
        BoxShadow(
          color: AppColors.accent.withValues(alpha: 0.35),
          blurRadius: 24,
          offset: const Offset(0, 8),
          spreadRadius: -6,
        ),
        BoxShadow(
          color: AppColors.accent.withValues(alpha: 0.18),
          blurRadius: 0,
          spreadRadius: 0.5,
        ),
      ];
}

class AppTheme {
  AppTheme._();

  /// Basliklar ve sayilar. Dar, teknik karakterli.
  static TextStyle display(
    double size, {
    FontWeight weight = FontWeight.w600,
    Color? color,
    double letterSpacing = -0.3,
    double? height,
  }) {
    return GoogleFonts.spaceGrotesk(
      fontSize: size,
      fontWeight: weight,
      color: color ?? AppColors.foreground,
      letterSpacing: letterSpacing,
      height: height,
    );
  }

  /// Bolum ustu kucuk etiket: "SAĞLIK PUANI" gibi. Buyuk harf + genis
  /// harf araligi, tasarimin tekrar eden bir kalibi.
  static TextStyle overline({Color? color}) {
    return GoogleFonts.manrope(
      fontSize: 11,
      fontWeight: FontWeight.w600,
      letterSpacing: 1.6,
      color: color ?? AppColors.foregroundDim,
    );
  }

  static ThemeData get dark {
    const colorScheme = ColorScheme.dark(
      primary: AppColors.accent,
      onPrimary: AppColors.onAccent,
      secondary: AppColors.info,
      onSecondary: AppColors.onAccent,
      error: AppColors.danger,
      onError: Colors.white,
      surface: AppColors.surface,
      onSurface: AppColors.foreground,
    );

    final base = GoogleFonts.manropeTextTheme(ThemeData.dark().textTheme);

    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.dark,
      colorScheme: colorScheme,
      scaffoldBackgroundColor: AppColors.background,
      dividerColor: AppColors.border,

      // Android'in varsayilan zoom/fade gecisi yerine iki platformda da
      // ayni, yumusak kaydirma gecisi.
      pageTransitionsTheme: const PageTransitionsTheme(
        builders: {
          TargetPlatform.android: CupertinoPageTransitionsBuilder(),
          TargetPlatform.iOS: CupertinoPageTransitionsBuilder(),
        },
      ),

      appBarTheme: AppBarTheme(
        backgroundColor: AppColors.background,
        foregroundColor: AppColors.foreground,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: false,
        titleTextStyle: display(19),
      ),

      textTheme: base.copyWith(
        titleLarge: display(22),
        titleMedium: display(17),
        titleSmall: display(15),
        bodyLarge: GoogleFonts.manrope(
          fontSize: 15,
          color: AppColors.foreground,
          height: 1.5,
        ),
        bodyMedium: GoogleFonts.manrope(
          fontSize: 13.5,
          color: AppColors.foreground,
          height: 1.5,
        ),
        bodySmall: GoogleFonts.manrope(
          fontSize: 12.5,
          color: AppColors.foregroundMuted,
          height: 1.5,
        ),
        labelLarge: GoogleFonts.manrope(
          fontSize: 14,
          fontWeight: FontWeight.w600,
          color: AppColors.foreground,
        ),
      ),

      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: AppColors.surfaceRaised,
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 15),
        border: _fieldBorder(AppColors.borderStrong),
        enabledBorder: _fieldBorder(AppColors.borderStrong),
        focusedBorder: _fieldBorder(AppColors.accent, width: 1.4),
        errorBorder: _fieldBorder(AppColors.danger),
        focusedErrorBorder: _fieldBorder(AppColors.danger, width: 1.4),
        hintStyle: GoogleFonts.manrope(
          fontSize: 14,
          color: AppColors.foregroundFaint,
        ),
        labelStyle: GoogleFonts.manrope(
          fontSize: 13,
          color: AppColors.foregroundDim,
        ),
        floatingLabelStyle: GoogleFonts.manrope(
          fontSize: 13,
          color: AppColors.accent,
        ),
      ),

      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: AppColors.accent,
          foregroundColor: AppColors.onAccent,
          disabledBackgroundColor: AppColors.surfaceRaised,
          disabledForegroundColor: AppColors.foregroundFaint,
          minimumSize: const Size.fromHeight(52),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(AppRadius.field),
          ),
          elevation: 0,
          textStyle: GoogleFonts.manrope(
            fontWeight: FontWeight.w700,
            fontSize: 14.5,
          ),
        ),
      ),

      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: AppColors.accent,
          foregroundColor: AppColors.onAccent,
          minimumSize: const Size.fromHeight(52),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(AppRadius.field),
          ),
          textStyle: GoogleFonts.manrope(
            fontWeight: FontWeight.w700,
            fontSize: 14.5,
          ),
        ),
      ),

      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: AppColors.foregroundSecondary,
          minimumSize: const Size.fromHeight(52),
          side: const BorderSide(color: AppColors.borderStrong),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(AppRadius.field),
          ),
        ),
      ),

      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(
          foregroundColor: AppColors.accent,
          textStyle: GoogleFonts.manrope(fontWeight: FontWeight.w600, fontSize: 13.5),
        ),
      ),

      cardTheme: CardThemeData(
        color: AppColors.surface,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppRadius.card),
          side: const BorderSide(color: AppColors.border),
        ),
      ),

      chipTheme: ChipThemeData(
        backgroundColor: AppColors.surfaceRaised,
        side: const BorderSide(color: AppColors.borderStrong),
        labelStyle: GoogleFonts.manrope(
          fontSize: 12.5,
          color: AppColors.foregroundSecondary,
        ),
        shape: const StadiumBorder(),
      ),

      snackBarTheme: SnackBarThemeData(
        backgroundColor: AppColors.surfaceRaised,
        contentTextStyle: GoogleFonts.manrope(
          fontSize: 13.5,
          color: AppColors.foreground,
        ),
        behavior: SnackBarBehavior.floating,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppRadius.tile),
        ),
      ),

      dialogTheme: DialogThemeData(
        backgroundColor: AppColors.surface,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppRadius.card),
          side: const BorderSide(color: AppColors.border),
        ),
        titleTextStyle: display(17),
      ),

      bottomSheetTheme: const BottomSheetThemeData(
        backgroundColor: AppColors.surface,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.vertical(top: Radius.circular(AppRadius.hero)),
        ),
      ),

      progressIndicatorTheme: const ProgressIndicatorThemeData(
        color: AppColors.accent,
        linearTrackColor: AppColors.surfaceSunken,
        circularTrackColor: AppColors.surfaceSunken,
      ),

      dividerTheme: const DividerThemeData(
        color: AppColors.border,
        thickness: 1,
        space: 1,
      ),

      floatingActionButtonTheme: FloatingActionButtonThemeData(
        backgroundColor: AppColors.accent,
        foregroundColor: AppColors.onAccent,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppRadius.field),
        ),
      ),

      extensions: const [
        AppSemanticColors(
          border: AppColors.border,
          borderStrong: AppColors.borderStrong,
          surfaceMuted: AppColors.surfaceRaised,
          surfaceSunken: AppColors.surfaceSunken,
          foregroundMuted: AppColors.foregroundMuted,
          foregroundDim: AppColors.foregroundDim,
          brandStrong: AppColors.accentBright,
          success: AppColors.success,
          danger: AppColors.danger,
          accent: AppColors.warning,
          info: AppColors.info,
          onAccent: AppColors.onAccent,
        ),
      ],
    );
  }

  static OutlineInputBorder _fieldBorder(Color color, {double width = 1}) {
    return OutlineInputBorder(
      borderRadius: BorderRadius.circular(AppRadius.field),
      borderSide: BorderSide(color: color, width: width),
    );
  }
}

/// Standart ColorScheme'de karsiligi olmayan semantik renkler.
///
/// NOT: `accent` alani geriye donuk uyumluluk icin UYARI (warning) rengini
/// tasir -- mevcut ekranlar "orta aciliyet / dikkat" anlaminda bu adi
/// kullaniyordu. Marka vurgusu icin `Theme.of(context).colorScheme.primary`
/// ya da dogrudan `AppColors.accent` kullanilmalidir.
class AppSemanticColors extends ThemeExtension<AppSemanticColors> {
  final Color border;
  final Color borderStrong;
  final Color surfaceMuted;
  final Color surfaceSunken;
  final Color foregroundMuted;
  final Color foregroundDim;
  final Color brandStrong;
  final Color success;
  final Color danger;

  /// Uyari rengi (turuncu). Ad geriye donuk uyumluluk icin korunuyor.
  final Color accent;
  final Color info;
  final Color onAccent;

  const AppSemanticColors({
    required this.border,
    required this.borderStrong,
    required this.surfaceMuted,
    required this.surfaceSunken,
    required this.foregroundMuted,
    required this.foregroundDim,
    required this.brandStrong,
    required this.success,
    required this.danger,
    required this.accent,
    required this.info,
    required this.onAccent,
  });

  @override
  AppSemanticColors copyWith({
    Color? border,
    Color? borderStrong,
    Color? surfaceMuted,
    Color? surfaceSunken,
    Color? foregroundMuted,
    Color? foregroundDim,
    Color? brandStrong,
    Color? success,
    Color? danger,
    Color? accent,
    Color? info,
    Color? onAccent,
  }) {
    return AppSemanticColors(
      border: border ?? this.border,
      borderStrong: borderStrong ?? this.borderStrong,
      surfaceMuted: surfaceMuted ?? this.surfaceMuted,
      surfaceSunken: surfaceSunken ?? this.surfaceSunken,
      foregroundMuted: foregroundMuted ?? this.foregroundMuted,
      foregroundDim: foregroundDim ?? this.foregroundDim,
      brandStrong: brandStrong ?? this.brandStrong,
      success: success ?? this.success,
      danger: danger ?? this.danger,
      accent: accent ?? this.accent,
      info: info ?? this.info,
      onAccent: onAccent ?? this.onAccent,
    );
  }

  @override
  AppSemanticColors lerp(ThemeExtension<AppSemanticColors>? other, double t) {
    if (other is! AppSemanticColors) return this;
    return AppSemanticColors(
      border: Color.lerp(border, other.border, t)!,
      borderStrong: Color.lerp(borderStrong, other.borderStrong, t)!,
      surfaceMuted: Color.lerp(surfaceMuted, other.surfaceMuted, t)!,
      surfaceSunken: Color.lerp(surfaceSunken, other.surfaceSunken, t)!,
      foregroundMuted: Color.lerp(foregroundMuted, other.foregroundMuted, t)!,
      foregroundDim: Color.lerp(foregroundDim, other.foregroundDim, t)!,
      brandStrong: Color.lerp(brandStrong, other.brandStrong, t)!,
      success: Color.lerp(success, other.success, t)!,
      danger: Color.lerp(danger, other.danger, t)!,
      accent: Color.lerp(accent, other.accent, t)!,
      info: Color.lerp(info, other.info, t)!,
      onAccent: Color.lerp(onAccent, other.onAccent, t)!,
    );
  }
}

extension AppThemeContext on BuildContext {
  AppSemanticColors get appColors => Theme.of(this).extension<AppSemanticColors>()!;
}
