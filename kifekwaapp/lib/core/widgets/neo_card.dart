import 'package:flutter/material.dart';

import '../theme/app_colors.dart';
import '../theme/neo_brutal_theme.dart';

/// Style variants pour NeoCard
enum NeoCardStyle {
  /// Style par défaut avec ombre standard
  standard,

  /// Style flat sans ombre
  flat,

  /// Style avec petite ombre
  small,

  /// Style avec grande ombre (pour modales, éléments importants)
  elevated,
}

/// Widget NeoCard - Conteneur principal néo-brutaliste.
///
/// Caractéristiques :
/// - Bordure 2.5px noire
/// - Border-radius 12px
/// - Ombre décalée 4px
/// - Animation pressed avec ombre réduite à 1px et translation de 2px
///
/// Exemple d'utilisation :
/// ```dart
/// NeoCard(
///   color: AppColors.skyBlue,
///   onTap: () => print('Tapped!'),
///   child: Text('Hello Kifekwa?'),
/// )
/// ```
class NeoCard extends StatefulWidget {
  const NeoCard({
    super.key,
    required this.child,
    this.color,
    this.onTap,
    this.style = NeoCardStyle.standard,
    this.padding,
    this.margin,
    this.borderRadius,
    this.borderWidth,
    this.borderColor,
    this.shadowColor,
    this.enabled = true,
  });

  /// Contenu de la carte
  final Widget child;

  /// Couleur de fond de la carte (défaut: AppColors.white)
  final Color? color;

  /// Callback au tap (si null, la carte n'est pas cliquable)
  final VoidCallback? onTap;

  /// Style de la carte (standard, flat, small, elevated)
  final NeoCardStyle style;

  /// Padding intérieur (défaut: 16px)
  final EdgeInsetsGeometry? padding;

  /// Margin extérieur
  final EdgeInsetsGeometry? margin;

  /// Border radius personnalisé (défaut: 12px)
  final double? borderRadius;

  /// Épaisseur de bordure personnalisée (défaut: 2.5px)
  final double? borderWidth;

  /// Couleur de bordure personnalisée (défaut: AppColors.border)
  final Color? borderColor;

  /// Couleur d'ombre personnalisée (défaut: AppColors.shadow)
  final Color? shadowColor;

  /// Si false, la carte est affichée en état disabled (opacity 0.5)
  final bool enabled;

  @override
  State<NeoCard> createState() => _NeoCardState();
}

class _NeoCardState extends State<NeoCard> with SingleTickerProviderStateMixin {
  bool _isPressed = false;

  /// Détermine si la carte est interactive
  bool get _isClickable => widget.onTap != null && widget.enabled;

  /// Offset d'ombre selon le style
  Offset get _shadowOffset {
    if (!widget.enabled) return Offset.zero;
    if (_isPressed) return NeoBrutalTheme.shadowOffsetPressed;

    return switch (widget.style) {
      NeoCardStyle.standard => NeoBrutalTheme.shadowOffset,
      NeoCardStyle.flat => Offset.zero,
      NeoCardStyle.small => NeoBrutalTheme.shadowOffsetSmall,
      NeoCardStyle.elevated => NeoBrutalTheme.shadowOffsetLarge,
    };
  }

  /// Translation quand pressé (2px dans les deux directions)
  Offset get _pressedTranslation {
    if (!_isPressed) return Offset.zero;
    // Translation = différence entre ombre normale et ombre pressée
    final normalOffset = switch (widget.style) {
      NeoCardStyle.standard => NeoBrutalTheme.shadowOffset,
      NeoCardStyle.flat => Offset.zero,
      NeoCardStyle.small => NeoBrutalTheme.shadowOffsetSmall,
      NeoCardStyle.elevated => NeoBrutalTheme.shadowOffsetLarge,
    };
    return Offset(
      normalOffset.dx - NeoBrutalTheme.shadowOffsetPressed.dx,
      normalOffset.dy - NeoBrutalTheme.shadowOffsetPressed.dy,
    );
  }

  void _handleTapDown(TapDownDetails details) {
    if (!_isClickable) return;
    setState(() => _isPressed = true);
  }

  void _handleTapUp(TapUpDetails details) {
    if (!_isClickable) return;
    setState(() => _isPressed = false);
  }

  void _handleTapCancel() {
    if (!_isClickable) return;
    setState(() => _isPressed = false);
  }

  @override
  Widget build(BuildContext context) {
    final effectiveBorderRadius =
        widget.borderRadius ?? NeoBrutalTheme.borderRadiusMedium;
    final effectiveBorderWidth =
        widget.borderWidth ?? NeoBrutalTheme.borderWidth;
    final effectiveColor = widget.color ?? AppColors.white;
    final effectiveBorderColor = widget.borderColor ?? AppColors.border;
    final effectiveShadowColor = widget.shadowColor ?? AppColors.shadow;
    final effectivePadding =
        widget.padding ?? const EdgeInsets.all(NeoBrutalTheme.paddingL);

    // Opacity réduite si disabled
    final opacity = widget.enabled ? 1.0 : 0.5;

    // BoxShadow selon l'état
    final boxShadow = _shadowOffset == Offset.zero
        ? <BoxShadow>[]
        : [
            BoxShadow(
              color: effectiveShadowColor,
              offset: _shadowOffset,
              blurRadius: 0,
              spreadRadius: 0,
            ),
          ];

    // Décoration de la carte
    final decoration = BoxDecoration(
      color: effectiveColor,
      borderRadius: BorderRadius.circular(effectiveBorderRadius),
      border: Border.all(
        color: widget.enabled
            ? effectiveBorderColor
            : effectiveBorderColor.withValues(alpha: 0.5),
        width: effectiveBorderWidth,
      ),
      boxShadow: boxShadow,
    );

    Widget cardContent = AnimatedContainer(
      duration: NeoBrutalTheme.animationDurationFast,
      curve: NeoBrutalTheme.animationCurve,
      decoration: decoration,
      padding: effectivePadding,
      transform: Matrix4.translationValues(
        _pressedTranslation.dx,
        _pressedTranslation.dy,
        0,
      ),
      child: widget.child,
    );

    // Wrap avec Opacity si nécessaire
    if (!widget.enabled) {
      cardContent = Opacity(
        opacity: opacity,
        child: cardContent,
      );
    }

    // Wrap avec GestureDetector si cliquable
    if (_isClickable) {
      cardContent = GestureDetector(
        onTapDown: _handleTapDown,
        onTapUp: _handleTapUp,
        onTapCancel: _handleTapCancel,
        onTap: widget.onTap,
        child: cardContent,
      );
    }

    // Wrap avec margin si spécifié
    if (widget.margin != null) {
      cardContent = Padding(
        padding: widget.margin!,
        child: cardContent,
      );
    }

    return cardContent;
  }
}
