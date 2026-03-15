import 'package:flutter/material.dart';

import '../theme/app_colors.dart';
import '../theme/neo_brutal_theme.dart';

/// Widget NeoFAB - Bouton d'action flottant néo-brutaliste.
///
/// Caractéristiques :
/// - Dimensions fixes 56×56px
/// - Border-radius 16px
/// - Fond hotPink par défaut
/// - Bordure 2.5px noire
/// - Ombre décalée 6px
/// - Animation pressed avec ombre réduite à 1px et translation de 5px
///
/// Note : La position (bottom-right) est gérée par le parent,
/// pas par le widget lui-même.
///
/// Exemple d'utilisation :
/// ```dart
/// Scaffold(
///   floatingActionButton: NeoFAB(
///     onPressed: () => _openCreateSheet(),
///   ),
/// )
///
/// // Avec icône personnalisée
/// NeoFAB(
///   color: AppColors.mint,
///   onPressed: _addItem,
///   child: Icon(Icons.edit, color: AppColors.border),
/// )
/// ```
class NeoFAB extends StatefulWidget {
  const NeoFAB({
    super.key,
    this.onPressed,
    this.child,
    this.color,
    this.enabled = true,
  });

  /// Callback au tap (si null, le FAB est visuellement disabled)
  final VoidCallback? onPressed;

  /// Contenu du FAB (défaut: Icon(Icons.add))
  final Widget? child;

  /// Couleur de fond du FAB (défaut: AppColors.hotPink)
  final Color? color;

  /// Si false, le FAB est affiché en état disabled (opacity 0.5)
  final bool enabled;

  @override
  State<NeoFAB> createState() => _NeoFABState();
}

class _NeoFABState extends State<NeoFAB> {
  bool _isPressed = false;

  /// Détermine si le FAB est interactif
  bool get _isClickable => widget.onPressed != null && widget.enabled;

  /// Offset d'ombre selon l'état
  Offset get _shadowOffset {
    if (!widget.enabled) return Offset.zero;
    if (_isPressed) return NeoBrutalTheme.shadowOffsetPressed;
    return NeoBrutalTheme.shadowOffsetLarge;
  }

  /// Translation quand pressé (différence entre ombre large et pressée)
  Offset get _pressedTranslation {
    if (!_isPressed) return Offset.zero;
    return Offset(
      NeoBrutalTheme.shadowOffsetLarge.dx -
          NeoBrutalTheme.shadowOffsetPressed.dx,
      NeoBrutalTheme.shadowOffsetLarge.dy -
          NeoBrutalTheme.shadowOffsetPressed.dy,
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
    final effectiveColor = widget.color ?? AppColors.hotPink;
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

    // Décoration du FAB
    final decoration = BoxDecoration(
      color: effectiveColor,
      borderRadius: BorderRadius.circular(NeoBrutalTheme.borderRadiusLarge),
      border: Border.all(
        color: effectiveBorderColor,
        width: NeoBrutalTheme.borderWidth,
      ),
      boxShadow: boxShadow,
    );

    // Contenu par défaut : icône +
    final defaultChild = Icon(
      Icons.add,
      color: AppColors.border,
      size: 28,
    );

    // Contenu du FAB
    Widget fabContent = AnimatedContainer(
      duration: NeoBrutalTheme.animationDurationFast,
      curve: NeoBrutalTheme.animationCurve,
      width: NeoBrutalTheme.fabSize,
      height: NeoBrutalTheme.fabSize,
      decoration: decoration,
      transform: Matrix4.translationValues(
        _pressedTranslation.dx,
        _pressedTranslation.dy,
        0,
      ),
      child: Center(
        child: widget.child ?? defaultChild,
      ),
    );

    // Wrap avec Opacity si disabled
    if (!widget.enabled) {
      fabContent = Opacity(
        opacity: 0.5,
        child: fabContent,
      );
    }

    // Wrap avec GestureDetector si cliquable
    if (_isClickable) {
      fabContent = GestureDetector(
        onTapDown: _handleTapDown,
        onTapUp: _handleTapUp,
        onTapCancel: _handleTapCancel,
        onTap: widget.onPressed,
        child: fabContent,
      );
    }

    return fabContent;
  }
}
