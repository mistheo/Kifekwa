import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import 'app_colors.dart';
import 'neo_brutal_theme.dart';

/// Thème global de l'application Kifekwa.
///
/// Utilise le style néo-brutalisme pastel avec :
/// - Polices : Syne (titres) et Space Mono (body)
/// - Couleurs pastel avec fond cream
/// - Bordures épaisses et ombres décalées
class AppTheme {
  AppTheme._();

  // ============================================
  // TEXT STYLE HELPERS
  // ============================================

  /// Heading small - Syne 20px bold
  static TextStyle get headingSmall => GoogleFonts.syne(
        fontSize: 20,
        fontWeight: FontWeight.w700,
        color: AppColors.border,
      );

  /// Body medium - Space Mono 14px
  static TextStyle get bodyMedium => GoogleFonts.spaceMono(
        fontSize: 14,
        fontWeight: FontWeight.w400,
        color: AppColors.border,
        letterSpacing: 0.25,
      );

  /// Button medium - Space Mono 14px bold
  static TextStyle get buttonMedium => GoogleFonts.spaceMono(
        fontSize: 14,
        fontWeight: FontWeight.w700,
        color: AppColors.border,
        letterSpacing: 0.1,
      );

  // ============================================
  // THÈME PRINCIPAL
  // ============================================

  /// ThemeData light pour l'application
  static ThemeData get lightTheme => ThemeData(
        useMaterial3: true,
        brightness: Brightness.light,
        colorScheme: _colorScheme,
        scaffoldBackgroundColor: AppColors.cream,
        textTheme: _textTheme,
        elevatedButtonTheme: _elevatedButtonTheme,
        outlinedButtonTheme: _outlinedButtonTheme,
        textButtonTheme: _textButtonTheme,
        inputDecorationTheme: _inputDecorationTheme,
        cardTheme: _cardTheme,
        appBarTheme: _appBarTheme,
        bottomNavigationBarTheme: _bottomNavTheme,
        floatingActionButtonTheme: _fabTheme,
        chipTheme: _chipTheme,
        dialogTheme: _dialogTheme,
        bottomSheetTheme: _bottomSheetTheme,
        dividerTheme: _dividerTheme,
        extensions: const [
          NeoBrutalThemeExtension(),
        ],
      );

  // ============================================
  // COLOR SCHEME
  // ============================================

  static ColorScheme get _colorScheme => ColorScheme(
        brightness: Brightness.light,
        // Couleurs primaires
        primary: AppColors.hotPink,
        onPrimary: AppColors.border,
        primaryContainer: AppColors.pink,
        onPrimaryContainer: AppColors.border,
        // Couleurs secondaires
        secondary: AppColors.skyBlue,
        onSecondary: AppColors.border,
        secondaryContainer: AppColors.mint,
        onSecondaryContainer: AppColors.border,
        // Couleurs tertiaires
        tertiary: AppColors.lavender,
        onTertiary: AppColors.border,
        tertiaryContainer: AppColors.lilac,
        onTertiaryContainer: AppColors.border,
        // Couleurs d'erreur
        error: AppColors.error,
        onError: AppColors.border,
        errorContainer: AppColors.coral,
        onErrorContainer: AppColors.border,
        // Surface et fond
        surface: AppColors.cream,
        onSurface: AppColors.border,
        surfaceContainerHighest: AppColors.white,
        onSurfaceVariant: AppColors.border.withValues(alpha: 0.7),
        // Outline
        outline: AppColors.border,
        outlineVariant: AppColors.border.withValues(alpha: 0.5),
        // Autres
        shadow: AppColors.shadow,
        scrim: AppColors.border.withValues(alpha: 0.5),
        inverseSurface: AppColors.border,
        onInverseSurface: AppColors.cream,
        inversePrimary: AppColors.pink,
      );

  // ============================================
  // TYPOGRAPHIE
  // ============================================

  /// TextTheme avec Syne (headings) et Space Mono (body)
  static TextTheme get _textTheme {
    // Syne pour les titres (poids 600-800)
    final syneTextTheme = GoogleFonts.syneTextTheme();
    // Space Mono pour le corps
    final spaceMonoTextTheme = GoogleFonts.spaceMonoTextTheme();

    return TextTheme(
      // Display styles - Syne Extra-Bold
      displayLarge: syneTextTheme.displayLarge?.copyWith(
        fontSize: 57,
        fontWeight: FontWeight.w800,
        color: AppColors.border,
        letterSpacing: -0.25,
      ),
      displayMedium: syneTextTheme.displayMedium?.copyWith(
        fontSize: 45,
        fontWeight: FontWeight.w800,
        color: AppColors.border,
      ),
      displaySmall: syneTextTheme.displaySmall?.copyWith(
        fontSize: 36,
        fontWeight: FontWeight.w700,
        color: AppColors.border,
      ),
      // Headline styles - Syne Bold
      headlineLarge: syneTextTheme.headlineLarge?.copyWith(
        fontSize: 32,
        fontWeight: FontWeight.w700,
        color: AppColors.border,
      ),
      headlineMedium: syneTextTheme.headlineMedium?.copyWith(
        fontSize: 28,
        fontWeight: FontWeight.w700,
        color: AppColors.border,
      ),
      headlineSmall: syneTextTheme.headlineSmall?.copyWith(
        fontSize: 24,
        fontWeight: FontWeight.w600,
        color: AppColors.border,
      ),
      // Title styles - Syne Semi-Bold
      titleLarge: syneTextTheme.titleLarge?.copyWith(
        fontSize: 22,
        fontWeight: FontWeight.w600,
        color: AppColors.border,
      ),
      titleMedium: syneTextTheme.titleMedium?.copyWith(
        fontSize: 16,
        fontWeight: FontWeight.w600,
        color: AppColors.border,
        letterSpacing: 0.15,
      ),
      titleSmall: syneTextTheme.titleSmall?.copyWith(
        fontSize: 14,
        fontWeight: FontWeight.w600,
        color: AppColors.border,
        letterSpacing: 0.1,
      ),
      // Body styles - Space Mono
      bodyLarge: spaceMonoTextTheme.bodyLarge?.copyWith(
        fontSize: 16,
        fontWeight: FontWeight.w400,
        color: AppColors.border,
        letterSpacing: 0.5,
      ),
      bodyMedium: spaceMonoTextTheme.bodyMedium?.copyWith(
        fontSize: 14,
        fontWeight: FontWeight.w400,
        color: AppColors.border,
        letterSpacing: 0.25,
      ),
      bodySmall: spaceMonoTextTheme.bodySmall?.copyWith(
        fontSize: 12,
        fontWeight: FontWeight.w400,
        color: AppColors.border.withValues(alpha: 0.7),
        letterSpacing: 0.4,
      ),
      // Label styles - Space Mono Bold
      labelLarge: spaceMonoTextTheme.labelLarge?.copyWith(
        fontSize: 14,
        fontWeight: FontWeight.w700,
        color: AppColors.border,
        letterSpacing: 0.1,
      ),
      labelMedium: spaceMonoTextTheme.labelMedium?.copyWith(
        fontSize: 12,
        fontWeight: FontWeight.w700,
        color: AppColors.border,
        letterSpacing: 0.5,
      ),
      labelSmall: spaceMonoTextTheme.labelSmall?.copyWith(
        fontSize: 11,
        fontWeight: FontWeight.w700,
        color: AppColors.border,
        letterSpacing: 0.5,
      ),
    );
  }

  // ============================================
  // BUTTON THEMES
  // ============================================

  static ElevatedButtonThemeData get _elevatedButtonTheme =>
      ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: AppColors.skyBlue,
          foregroundColor: AppColors.border,
          elevation: 0,
          padding: const EdgeInsets.symmetric(
            horizontal: NeoBrutalTheme.paddingL,
            vertical: NeoBrutalTheme.paddingM,
          ),
          minimumSize: const Size(0, NeoBrutalTheme.buttonHeight),
          shape: RoundedRectangleBorder(
            borderRadius: NeoBrutalTheme.radiusMedium,
            side: const BorderSide(
              color: AppColors.border,
              width: NeoBrutalTheme.borderWidth,
            ),
          ),
          textStyle: GoogleFonts.spaceMono(
            fontSize: 14,
            fontWeight: FontWeight.w700,
            letterSpacing: 0.1,
          ),
        ),
      );

  static OutlinedButtonThemeData get _outlinedButtonTheme =>
      OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          backgroundColor: AppColors.white,
          foregroundColor: AppColors.border,
          padding: const EdgeInsets.symmetric(
            horizontal: NeoBrutalTheme.paddingL,
            vertical: NeoBrutalTheme.paddingM,
          ),
          minimumSize: const Size(0, NeoBrutalTheme.buttonHeight),
          shape: RoundedRectangleBorder(
            borderRadius: NeoBrutalTheme.radiusMedium,
          ),
          side: const BorderSide(
            color: AppColors.border,
            width: NeoBrutalTheme.borderWidth,
          ),
          textStyle: GoogleFonts.spaceMono(
            fontSize: 14,
            fontWeight: FontWeight.w700,
            letterSpacing: 0.1,
          ),
        ),
      );

  static TextButtonThemeData get _textButtonTheme => TextButtonThemeData(
        style: TextButton.styleFrom(
          foregroundColor: AppColors.border,
          padding: const EdgeInsets.symmetric(
            horizontal: NeoBrutalTheme.paddingM,
            vertical: NeoBrutalTheme.paddingS,
          ),
          textStyle: GoogleFonts.spaceMono(
            fontSize: 14,
            fontWeight: FontWeight.w700,
            letterSpacing: 0.1,
            decoration: TextDecoration.underline,
          ),
        ),
      );

  // ============================================
  // INPUT DECORATION THEME
  // ============================================

  static InputDecorationTheme get _inputDecorationTheme => InputDecorationTheme(
        filled: true,
        fillColor: AppColors.white,
        contentPadding: const EdgeInsets.symmetric(
          horizontal: NeoBrutalTheme.paddingL,
          vertical: NeoBrutalTheme.paddingM,
        ),
        border: OutlineInputBorder(
          borderRadius: NeoBrutalTheme.radiusSmall,
          borderSide: const BorderSide(
            color: AppColors.border,
            width: NeoBrutalTheme.borderWidthThin,
          ),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: NeoBrutalTheme.radiusSmall,
          borderSide: const BorderSide(
            color: AppColors.border,
            width: NeoBrutalTheme.borderWidthThin,
          ),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: NeoBrutalTheme.radiusSmall,
          borderSide: const BorderSide(
            color: AppColors.hotPink,
            width: NeoBrutalTheme.borderWidth,
          ),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: NeoBrutalTheme.radiusSmall,
          borderSide: const BorderSide(
            color: AppColors.error,
            width: NeoBrutalTheme.borderWidthThin,
          ),
        ),
        focusedErrorBorder: OutlineInputBorder(
          borderRadius: NeoBrutalTheme.radiusSmall,
          borderSide: const BorderSide(
            color: AppColors.error,
            width: NeoBrutalTheme.borderWidth,
          ),
        ),
        labelStyle: GoogleFonts.spaceMono(
          fontSize: 13,
          fontWeight: FontWeight.w700,
          color: AppColors.border,
        ),
        hintStyle: GoogleFonts.spaceMono(
          fontSize: 14,
          fontWeight: FontWeight.w400,
          color: AppColors.border.withValues(alpha: 0.5),
        ),
        errorStyle: GoogleFonts.spaceMono(
          fontSize: 12,
          fontWeight: FontWeight.w400,
          color: AppColors.error,
        ),
      );

  // ============================================
  // CARD THEME
  // ============================================

  static CardThemeData get _cardTheme => CardThemeData(
        color: AppColors.white,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: NeoBrutalTheme.radiusMedium,
          side: const BorderSide(
            color: AppColors.border,
            width: NeoBrutalTheme.borderWidth,
          ),
        ),
      );

  // ============================================
  // APP BAR THEME
  // ============================================

  static AppBarTheme get _appBarTheme => AppBarTheme(
        backgroundColor: AppColors.cream,
        foregroundColor: AppColors.border,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: false,
        titleTextStyle: GoogleFonts.syne(
          fontSize: 22,
          fontWeight: FontWeight.w700,
          color: AppColors.border,
        ),
        iconTheme: const IconThemeData(
          color: AppColors.border,
          size: 24,
        ),
      );

  // ============================================
  // BOTTOM NAVIGATION BAR THEME
  // ============================================

  static BottomNavigationBarThemeData get _bottomNavTheme =>
      BottomNavigationBarThemeData(
        backgroundColor: AppColors.white,
        elevation: 0,
        type: BottomNavigationBarType.fixed,
        selectedItemColor: AppColors.hotPink,
        unselectedItemColor: AppColors.border.withValues(alpha: 0.6),
        selectedLabelStyle: GoogleFonts.spaceMono(
          fontSize: 11,
          fontWeight: FontWeight.w700,
        ),
        unselectedLabelStyle: GoogleFonts.spaceMono(
          fontSize: 11,
          fontWeight: FontWeight.w400,
        ),
        showSelectedLabels: true,
        showUnselectedLabels: true,
      );

  // ============================================
  // FAB THEME
  // ============================================

  static FloatingActionButtonThemeData get _fabTheme =>
      FloatingActionButtonThemeData(
        backgroundColor: AppColors.hotPink,
        foregroundColor: AppColors.border,
        elevation: 0,
        highlightElevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: NeoBrutalTheme.radiusLarge,
          side: const BorderSide(
            color: AppColors.border,
            width: NeoBrutalTheme.borderWidth,
          ),
        ),
        sizeConstraints: const BoxConstraints.tightFor(
          width: NeoBrutalTheme.fabSize,
          height: NeoBrutalTheme.fabSize,
        ),
      );

  // ============================================
  // CHIP THEME
  // ============================================

  static ChipThemeData get _chipTheme => ChipThemeData(
        backgroundColor: AppColors.white,
        selectedColor: AppColors.skyBlue,
        disabledColor: AppColors.white.withValues(alpha: 0.5),
        labelStyle: GoogleFonts.spaceMono(
          fontSize: 12,
          fontWeight: FontWeight.w700,
          color: AppColors.border,
        ),
        secondaryLabelStyle: GoogleFonts.spaceMono(
          fontSize: 12,
          fontWeight: FontWeight.w700,
          color: AppColors.border,
        ),
        padding: const EdgeInsets.symmetric(
          horizontal: NeoBrutalTheme.paddingM,
          vertical: NeoBrutalTheme.paddingS,
        ),
        shape: RoundedRectangleBorder(
          borderRadius: NeoBrutalTheme.radiusPill,
          side: const BorderSide(
            color: AppColors.border,
            width: NeoBrutalTheme.borderWidthThin,
          ),
        ),
      );

  // ============================================
  // DIALOG THEME
  // ============================================

  static DialogThemeData get _dialogTheme => DialogThemeData(
        backgroundColor: AppColors.cream,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: NeoBrutalTheme.radiusMedium,
          side: const BorderSide(
            color: AppColors.border,
            width: NeoBrutalTheme.borderWidth,
          ),
        ),
        titleTextStyle: GoogleFonts.syne(
          fontSize: 22,
          fontWeight: FontWeight.w700,
          color: AppColors.border,
        ),
        contentTextStyle: GoogleFonts.spaceMono(
          fontSize: 14,
          fontWeight: FontWeight.w400,
          color: AppColors.border,
        ),
      );

  // ============================================
  // BOTTOM SHEET THEME
  // ============================================

  static BottomSheetThemeData get _bottomSheetTheme => BottomSheetThemeData(
        backgroundColor: AppColors.cream,
        elevation: 0,
        shape: const RoundedRectangleBorder(
          borderRadius: BorderRadius.vertical(
            top: Radius.circular(NeoBrutalTheme.borderRadiusLarge),
          ),
          side: BorderSide(
            color: AppColors.border,
            width: NeoBrutalTheme.borderWidth,
          ),
        ),
        dragHandleColor: AppColors.border,
        dragHandleSize: const Size(40, 4),
      );

  // ============================================
  // DIVIDER THEME
  // ============================================

  static DividerThemeData get _dividerTheme => DividerThemeData(
        color: AppColors.border.withValues(alpha: 0.2),
        thickness: 1,
        space: NeoBrutalTheme.paddingL,
      );
}

// ============================================
// THEME EXTENSION
// ============================================

/// Extension de thème pour accéder aux constantes néo-brutalistes
/// via `Theme.of(context).extension<NeoBrutalThemeExtension>()`
class NeoBrutalThemeExtension extends ThemeExtension<NeoBrutalThemeExtension> {
  const NeoBrutalThemeExtension({
    this.borderWidth = NeoBrutalTheme.borderWidth,
    this.shadowOffset = NeoBrutalTheme.shadowOffset,
    this.borderRadiusMedium = NeoBrutalTheme.borderRadiusMedium,
  });

  final double borderWidth;
  final Offset shadowOffset;
  final double borderRadiusMedium;

  @override
  NeoBrutalThemeExtension copyWith({
    double? borderWidth,
    Offset? shadowOffset,
    double? borderRadiusMedium,
  }) {
    return NeoBrutalThemeExtension(
      borderWidth: borderWidth ?? this.borderWidth,
      shadowOffset: shadowOffset ?? this.shadowOffset,
      borderRadiusMedium: borderRadiusMedium ?? this.borderRadiusMedium,
    );
  }

  @override
  NeoBrutalThemeExtension lerp(
    covariant ThemeExtension<NeoBrutalThemeExtension>? other,
    double t,
  ) {
    if (other is! NeoBrutalThemeExtension) {
      return this;
    }
    return NeoBrutalThemeExtension(
      borderWidth: lerpDouble(borderWidth, other.borderWidth, t) ?? borderWidth,
      shadowOffset: Offset.lerp(shadowOffset, other.shadowOffset, t) ??
          shadowOffset,
      borderRadiusMedium:
          lerpDouble(borderRadiusMedium, other.borderRadiusMedium, t) ??
              borderRadiusMedium,
    );
  }
}

/// Helper pour lerp double
double? lerpDouble(double? a, double? b, double t) {
  if (a == null && b == null) return null;
  a ??= 0.0;
  b ??= 0.0;
  return a + (b - a) * t;
}
