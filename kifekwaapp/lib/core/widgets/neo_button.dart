import 'package:flutter/material.dart';

import '../theme/app_colors.dart';
import '../theme/neo_brutal_theme.dart';

/// Variantes de taille pour NeoButton
enum NeoButtonSize {
  /// Taille standard (48px de hauteur)
  standard,

  /// Petite taille (36px de hauteur)
  small,
}

/// Widget NeoButton - Bouton néo-brutaliste.
///
/// Caractéristiques :
/// - Bordure 2.5px noire
/// - Border-radius 12px
/// - Ombre décalée 4px
/// - Animation pressed avec ombre réduite à 1px et translation de 3px
/// - Versions standard (48px) et small (36px)
/// - Mode fullWidth pour s'étendre sur toute la largeur
///
/// Exemple d'utilisation :
/// ```dart
/// NeoButton(
///   label: 'Se connecter',
///   color: AppColors.skyBlue,
///   onPressed: () => print('Tapped!'),
/// )
///
/// NeoButton(
///   label: 'Confirmer',
///   size: NeoButtonSize.small,
///   fullWidth: true,
///   color: AppColors.success,
///   onPressed: _submit,
/// )
/// ```
class NeoButton extends StatefulWidget {
  const NeoButton({
    super.key,
    required this.label,
    this.onPressed,
    this.color,
    this.size = NeoButtonSize.standard,
    this.fullWidth = false,
    this.enabled = true,
  });

  /// Texte affiché sur le bouton (peut inclure des emojis)
  final String label;

  /// Callback au tap (si null, le bouton est visuellement disabled)
  final VoidCallback? onPressed;

  /// Couleur de fond du bouton (défaut: AppColors.skyBlue)
  final Color? color;

  /// Taille du bouton (standard: 48px, small: 36px)
  final NeoButtonSize size;

  /// Si true, le bouton s'étend sur toute la largeur disponible
  final bool fullWidth;

  /// Si false, le bouton est affiché en état disabled (opacity 0.5)
  final bool enabled;

  @override
  State<NeoButton> createState() => _NeoButtonState();
}

class _NeoButtonState extends State<NeoButton> {
  bool _isPressed = false;

  /// Détermine si le bouton est interactif
  bool get _isClickable => widget.onPressed != null && widget.enabled;

  /// Hauteur selon la taille
  double get _height => switch (widget.size) {
        NeoButtonSize.standard => NeoBrutalTheme.buttonHeight,
        NeoButtonSize.small => NeoBrutalTheme.buttonHeightSmall,
      };

  /// Padding horizontal selon la taille
  double get _horizontalPadding => switch (widget.size) {
        NeoButtonSize.standard => NeoBrutalTheme.paddingXL,
        NeoButtonSize.small => NeoBrutalTheme.paddingL,
      };

  /// Taille de police selon la taille du bouton
  double get _fontSize => switch (widget.size) {
        NeoButtonSize.standard => 16.0,
        NeoButtonSize.small => 14.0,
      };

  /// Offset d'ombre selon l'état
  Offset get _shadowOffset {
    if (!widget.enabled) return Offset.zero;
    if (_isPressed) return NeoBrutalTheme.shadowOffsetPressed;
    return NeoBrutalTheme.shadowOffset;
  }

  /// Translation quand pressé (différence entre ombre normale et pressée)
  Offset get _pressedTranslation {
    if (!_isPressed) return Offset.zero;
    return Offset(
      NeoBrutalTheme.shadowOffset.dx - NeoBrutalTheme.shadowOffsetPressed.dx,
      NeoBrutalTheme.shadowOffset.dy - NeoBrutalTheme.shadowOffsetPressed.dy,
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
    final effectiveColor = widget.color ?? AppColors.skyBlue;
    final effectiveBorderColor = widget.enabled
        ? AppColors.border
        : AppColors.border.withValues(alpha: 0.5);

    // BoxShadow selon l'état
    final boxShadow = _shadowOffset == Offset.zero
        ? <BoxShadow>[]
        : [
            BoxShadow(
              color: AppColors.shadow,
              offset: _shadowOffset,
              blurRadius: 0,
              spreadRadius: 0,
            ),
          ];

    // Décoration du bouton
    final decoration = BoxDecoration(
      color: effectiveColor,
      borderRadius: BorderRadius.circular(NeoBrutalTheme.borderRadiusMedium),
      border: Border.all(
        color: effectiveBorderColor,
        width: NeoBrutalTheme.borderWidth,
      ),
      boxShadow: boxShadow,
    );

    // Contenu du bouton (label centré)
    Widget buttonContent = AnimatedContainer(
      duration: NeoBrutalTheme.animationDurationFast,
      curve: NeoBrutalTheme.animationCurve,
      height: _height,
      padding: EdgeInsets.symmetric(horizontal: _horizontalPadding),
      decoration: decoration,
      transform: Matrix4.translationValues(
        _pressedTranslation.dx,
        _pressedTranslation.dy,
        0,
      ),
      child: Center(
        child: Text(
          widget.label,
          style: TextStyle(
            fontSize: _fontSize,
            fontWeight: FontWeight.w700,
            color: AppColors.border,
          ),
        ),
      ),
    );

    // Wrap avec Opacity si disabled
    if (!widget.enabled) {
      buttonContent = Opacity(
        opacity: 0.5,
        child: buttonContent,
      );
    }

    // Wrap avec GestureDetector si cliquable
    if (_isClickable) {
      buttonContent = GestureDetector(
        onTapDown: _handleTapDown,
        onTapUp: _handleTapUp,
        onTapCancel: _handleTapCancel,
        onTap: widget.onPressed,
        child: buttonContent,
      );
    }

    // Si fullWidth, contraindre la largeur
    if (widget.fullWidth) {
      buttonContent = SizedBox(
        width: double.infinity,
        child: buttonContent,
      );
    }

    return buttonContent;
  }
}
