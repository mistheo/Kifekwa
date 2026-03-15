import 'package:flutter/material.dart';

import 'app_colors.dart';

/// Constantes et helpers pour le style néo-brutalisme de Kifekwa.
///
/// Le néo-brutalisme se caractérise par :
/// - Bordures épaisses et noires (2-4px)
/// - Ombres décalées (offset shadows)
/// - Couleurs pastel vives
/// - Formes géométriques simples avec arrondis légers
class NeoBrutalTheme {
  NeoBrutalTheme._();

  // ============================================
  // BORDURES
  // ============================================

  /// Épaisseur de bordure standard (2.5px)
  static const double borderWidth = 2.5;

  /// Épaisseur de bordure fine (2px) - inputs, chips
  static const double borderWidthThin = 2.0;

  /// Épaisseur de bordure épaisse (3px) - navigation, headers
  static const double borderWidthThick = 3.0;

  /// Épaisseur de bordure extra-épaisse (4px) - logo, éléments principaux
  static const double borderWidthExtraThick = 4.0;

  // ============================================
  // OMBRES DÉCALÉES
  // ============================================

  /// Offset X de l'ombre standard
  static const double shadowOffsetX = 4.0;

  /// Offset Y de l'ombre standard
  static const double shadowOffsetY = 4.0;

  /// Offset d'ombre standard (4px, 4px)
  static const Offset shadowOffset = Offset(shadowOffsetX, shadowOffsetY);

  /// Offset d'ombre petit (2px, 2px) - chips, badges
  static const Offset shadowOffsetSmall = Offset(2.0, 2.0);

  /// Offset d'ombre pressé (1px, 1px) - état pressed
  static const Offset shadowOffsetPressed = Offset(1.0, 1.0);

  /// Offset d'ombre large (6px, 6px) - modales, FAB
  static const Offset shadowOffsetLarge = Offset(6.0, 6.0);

  // ============================================
  // BORDER RADIUS
  // ============================================

  /// Border radius petit (8px) - inputs, chips
  static const double borderRadiusSmall = 8.0;

  /// Border radius moyen (12px) - cards, boutons
  static const double borderRadiusMedium = 12.0;

  /// Border radius grand (16px) - modales, FAB
  static const double borderRadiusLarge = 16.0;

  /// Border radius pill (20px) - chips sélectionnables
  static const double borderRadiusPill = 20.0;

  /// Border radius rond (999px) - avatars, badges
  static const double borderRadiusRound = 999.0;

  // ============================================
  // ESPACEMENTS
  // ============================================

  /// Padding extra-small (4px)
  static const double paddingXS = 4.0;

  /// Padding small (8px)
  static const double paddingS = 8.0;

  /// Padding medium (12px)
  static const double paddingM = 12.0;

  /// Padding large (16px)
  static const double paddingL = 16.0;

  /// Padding extra-large (24px)
  static const double paddingXL = 24.0;

  /// Padding extra-extra-large (32px)
  static const double paddingXXL = 32.0;

  // ============================================
  // BORDER RADIUS HELPERS
  // ============================================

  /// BorderRadius petit
  static BorderRadius get radiusSmall =>
      BorderRadius.circular(borderRadiusSmall);

  /// BorderRadius moyen
  static BorderRadius get radiusMedium =>
      BorderRadius.circular(borderRadiusMedium);

  /// BorderRadius grand
  static BorderRadius get radiusLarge =>
      BorderRadius.circular(borderRadiusLarge);

  /// BorderRadius pill
  static BorderRadius get radiusPill => BorderRadius.circular(borderRadiusPill);

  /// BorderRadius rond
  static BorderRadius get radiusRound =>
      BorderRadius.circular(borderRadiusRound);

  // ============================================
  // BOX SHADOW HELPERS
  // ============================================

  /// Ombre standard néo-brutaliste
  static List<BoxShadow> boxShadow({
    Color? color,
    Offset? offset,
  }) {
    return [
      BoxShadow(
        color: color ?? AppColors.shadow,
        offset: offset ?? shadowOffset,
        blurRadius: 0,
        spreadRadius: 0,
      ),
    ];
  }

  /// Ombre petite (pour chips, badges)
  static List<BoxShadow> get boxShadowSmall => boxShadow(
        offset: shadowOffsetSmall,
      );

  /// Ombre état pressé
  static List<BoxShadow> get boxShadowPressed => boxShadow(
        offset: shadowOffsetPressed,
      );

  /// Ombre grande (pour modales, FAB)
  static List<BoxShadow> get boxShadowLarge => boxShadow(
        offset: shadowOffsetLarge,
      );

  /// Pas d'ombre (état disabled ou flat)
  static List<BoxShadow> get boxShadowNone => [];

  // ============================================
  // BOX DECORATION HELPERS
  // ============================================

  /// Décoration de carte néo-brutaliste standard
  static BoxDecoration cardDecoration({
    Color? color,
    double? borderRadius,
    double? borderWidth,
    Color? borderColor,
    Offset? shadowOffset,
    Color? shadowColor,
  }) {
    return BoxDecoration(
      color: color ?? AppColors.white,
      borderRadius: BorderRadius.circular(borderRadius ?? borderRadiusMedium),
      border: Border.all(
        color: borderColor ?? AppColors.border,
        width: borderWidth ?? NeoBrutalTheme.borderWidth,
      ),
      boxShadow: boxShadow(
        color: shadowColor,
        offset: shadowOffset,
      ),
    );
  }

  /// Décoration état pressé (ombre réduite + translation)
  static BoxDecoration pressedDecoration({
    Color? color,
    double? borderRadius,
    double? borderWidth,
    Color? borderColor,
  }) {
    return BoxDecoration(
      color: color ?? AppColors.white,
      borderRadius: BorderRadius.circular(borderRadius ?? borderRadiusMedium),
      border: Border.all(
        color: borderColor ?? AppColors.border,
        width: borderWidth ?? NeoBrutalTheme.borderWidth,
      ),
      boxShadow: boxShadowPressed,
    );
  }

  /// Décoration état disabled
  static BoxDecoration disabledDecoration({
    Color? color,
    double? borderRadius,
    double? borderWidth,
  }) {
    return BoxDecoration(
      color: (color ?? AppColors.white).withValues(alpha: 0.5),
      borderRadius: BorderRadius.circular(borderRadius ?? borderRadiusMedium),
      border: Border.all(
        color: AppColors.border.withValues(alpha: 0.5),
        width: borderWidth ?? NeoBrutalTheme.borderWidth,
      ),
    );
  }

  /// Décoration pour les inputs
  static BoxDecoration inputDecoration({
    Color? color,
    double? borderRadius,
    bool hasFocus = false,
    bool hasError = false,
  }) {
    Color bgColor = color ?? AppColors.white;
    Color borderColor = AppColors.border;

    if (hasError) {
      borderColor = AppColors.error;
    }

    return BoxDecoration(
      color: bgColor,
      borderRadius: BorderRadius.circular(borderRadius ?? borderRadiusSmall),
      border: Border.all(
        color: borderColor,
        width: borderWidthThin,
      ),
      boxShadow: hasFocus ? boxShadow(offset: const Offset(3, 3)) : boxShadowNone,
    );
  }

  /// Décoration pour les chips
  static BoxDecoration chipDecoration({
    Color? color,
    bool isSelected = false,
  }) {
    return BoxDecoration(
      color: color ?? AppColors.white,
      borderRadius: radiusPill,
      border: Border.all(
        color: AppColors.border,
        width: borderWidthThin,
      ),
      boxShadow: isSelected ? boxShadowSmall : boxShadowNone,
    );
  }

  // ============================================
  // ANIMATIONS
  // ============================================

  /// Durée d'animation standard
  static const Duration animationDuration = Duration(milliseconds: 150);

  /// Durée d'animation rapide
  static const Duration animationDurationFast = Duration(milliseconds: 100);

  /// Durée d'animation lente
  static const Duration animationDurationSlow = Duration(milliseconds: 250);

  /// Courbe d'animation standard
  static const Curve animationCurve = Curves.easeInOut;

  // ============================================
  // TAILLES
  // ============================================

  /// Taille du FAB
  static const double fabSize = 56.0;

  /// Taille d'un avatar small
  static const double avatarSizeSmall = 32.0;

  /// Taille d'un avatar medium
  static const double avatarSizeMedium = 40.0;

  /// Taille d'un avatar large
  static const double avatarSizeLarge = 56.0;

  /// Hauteur d'un bouton standard
  static const double buttonHeight = 48.0;

  /// Hauteur d'un bouton small
  static const double buttonHeightSmall = 36.0;

  /// Hauteur d'un input
  static const double inputHeight = 48.0;

  /// Hauteur du bottom nav
  static const double bottomNavHeight = 64.0;
}
