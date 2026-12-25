import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

/// Otorika mobil tasarim dili.
///
/// Web ile BIREBIR ayni palet (frontend/src/app/globals.css): sicak, yumusak
/// koyu tema. Renkler web ana sayfasindaki "Waves" shader'inin ailesinden
/// turetildi (kahve-komur zemin, krem metin, turuncu birincil, kiremit
/// hata); yapi (6px kart, 8px buton/girdi, 1px cizgi) posthog.com
/// olculerinden. Logo: krem harfler, kehribar isaretler (#E9A23B).
///
/// Neden degisti: onceki dil (neon zumrut, parlama golgeleri, gradyanli
/// butonlar, 20-26px yuvarlatma) "yapay zeka ile uretilmis uygulama"
/// kalibiydi. Kurallar web ile ayni: gradyan ve parlama yok, ayrim 1px
/// cizgi ve bosluk ile, golge yalnizca yuzen yuzeylerde.
///
/// Sinif ve alan adlari (accent, surfaceRaised...) eskisiyle ayni tutuldu
/// ki ekranlar degismeden yeni paleti alsin; "accent" artik birincil
/// eylem rengidir (turuncu).
class AppColors {
  AppColors._();

  // --- Zemin ve yuzeyler ---
  static const background = Color(0xFF17120F);
  static const surface = Color(0xFF1F1915);
  static const surfaceRaised = Color(0xFF261F1A);
  static const surfaceSunken = Color(0xFF120E0C);
  static const surfaceEdge = Color(0xFF1C1613);

  // --- Birincil eylem (web: --primary) ---
  static const accent = Color(0xFFE09543);
  static const accentBright = Color(0xFFEBA65A);
  static const accentDeep = Color(0xFFB8722A);

  /// Turuncu uzerine gelen metin/ikon rengi: koyu, beyaz degil.
  static const onAccent = Color(0xFF1A120D);

  /// Metin icindeki vurgu/baglanti (web: --brand). Turuncu dolgu rengi
  /// kucuk metinde ayni ailenin daha acik tonu kadar okunakli degil.
  static const link = Color(0xFFF0B878);

  /// Logonun isaret rengi (O'daki cizgi, A'daki ucgen): kehribar.
  static const logoMark = Color(0xFFE9A23B);

  // --- Semantik ---
  static const info = Color(0xFF9FB4D4);
  static const warning = Color(0xFFE9B35F);
  static const danger = Color(0xFFE2735E);
  static const success = Color(0xFFA9C48A);

  // --- Metin ---
  static const foreground = Color(0xFFECE2D3);
  static const foregroundSecondary = Color(0xFFD2C5B3);
  static const foregroundMuted = Color(0xFFAB9F8F);
  static const foregroundDim = Color(0xFF978B7C);
  static const foregroundFaint = Color(0xFF665D53);

  // --- Cizgiler ---
  static const border = Color(0xFF322A24);
  static const borderStrong = Color(0xFF43392F);
}

/// Tasarimdaki kose yaricaplari. Rastgele degerler yerine tek yerden
/// okunmasi, ekranlar arasi tutarliligi garanti eder.
class AppRadius {
  AppRadius._();

  /// Hap/rozet.
  static const pill = 999.0;

  /// One cikan kart (saglik puani gibi).
  static const hero = 8.0;

  /// Standart kart.
  static const card = 6.0;

  /// Girdi alani, arama cubugu, liste ogesi.
  static const field = 8.0;

  /// Ikon kutucugu.
  static const tile = 6.0;

  /// Kucuk rozet.
  static const badge = 4.0;
}

/// Golge olcegi. Web ile ayni kural: golge yalnizca "yuzen" yuzeylerde
/// (alt sayfa, menu). Parlama (glow) ve kart golgeleri KALDIRILDI; eski
/// cagri yerleri derlenmeye devam etsin diye getter'lar bos liste doner.
class AppShadows {
  AppShadows._();

  static List<BoxShadow> get sm => const [];
  static List<BoxShadow> get md => const [];

  /// Yuzen yuzey (web: --shadow-float).
  static List<BoxShadow> get lg => [
        BoxShadow(
          color: Colors.black.withValues(alpha: 0.65),
          blurRadius: 32,
          offset: const Offset(0, 12),
          spreadRadius: -12,
        ),
      ];

  static List<BoxShadow> get glow => const [];
}

class AppTheme {
  AppTheme._();

  /// Basliklar ve sayilar. Dar, teknik karakterli.
  static TextStyle display(
    double size, {
    FontWeight weight = FontWeight.w700,
    Color? color,
    double letterSpacing = -0.3,
    double? height,
  }) {
    return GoogleFonts.nunito(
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
    return GoogleFonts.nunito(
      fontSize: 11,
      fontWeight: FontWeight.w600,
      letterSpacing: 1.0,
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

    final base = GoogleFonts.nunitoTextTheme(ThemeData.dark().textTheme);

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
        bodyLarge: GoogleFonts.nunito(
          fontSize: 15,
          color: AppColors.foreground,
          height: 1.5,
        ),
        bodyMedium: GoogleFonts.nunito(
          fontSize: 13.5,
          color: AppColors.foreground,
          height: 1.5,
        ),
        bodySmall: GoogleFonts.nunito(
          fontSize: 12.5,
          color: AppColors.foregroundMuted,
          height: 1.5,
        ),
        labelLarge: GoogleFonts.nunito(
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
        hintStyle: GoogleFonts.nunito(
          fontSize: 14,
          color: AppColors.foregroundFaint,
        ),
        labelStyle: GoogleFonts.nunito(
          fontSize: 13,
          color: AppColors.foregroundDim,
        ),
        floatingLabelStyle: GoogleFonts.nunito(
          fontSize: 13,
          color: AppColors.link,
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
          textStyle: GoogleFonts.nunito(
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
          textStyle: GoogleFonts.nunito(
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
          foregroundColor: AppColors.link,
          textStyle: GoogleFonts.nunito(fontWeight: FontWeight.w700, fontSize: 13.5),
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
        labelStyle: GoogleFonts.nunito(
          fontSize: 12.5,
          color: AppColors.foregroundSecondary,
        ),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppRadius.badge),
        ),
      ),

      snackBarTheme: SnackBarThemeData(
        backgroundColor: AppColors.surfaceRaised,
        contentTextStyle: GoogleFonts.nunito(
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
