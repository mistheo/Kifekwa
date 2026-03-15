import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../theme/app_colors.dart';
import '../theme/neo_brutal_theme.dart';

/// Widget BackHeader - En-tête de page néo-brutaliste avec bouton retour.
///
/// Caractéristiques :
/// - Bouton retour avec icône flèche gauche (tap → context.pop())
/// - Titre en Syne 22px (titleLarge du thème)
/// - Action droite optionnelle (ex: bouton édition)
///
/// Exemple d'utilisation :
/// ```dart
/// BackHeader(title: 'Modifier le profil')
///
/// BackHeader(
///   title: 'Événement',
///   action: NeoButton(
///     label: '✏️',
///     size: NeoButtonSize.small,
///     color: AppColors.lemon,
///     onPressed: _edit,
///   ),
/// )
///
/// BackHeader(
///   title: 'Paramètres',
///   onBack: () => Navigator.of(context).pushReplacementNamed('/home'),
/// )
/// ```
class BackHeader extends StatefulWidget {
  const BackHeader({
    super.key,
    required this.title,
    this.onBack,
    this.action,
  });

  /// Titre affiché dans l'en-tête (Syne 22px)
  final String title;

  /// Callback personnalisé pour le bouton retour (défaut: context.pop())
  final VoidCallback? onBack;

  /// Widget optionnel affiché à droite (ex: bouton édition)
  final Widget? action;

  @override
  State<BackHeader> createState() => _BackHeaderState();
}

class _BackHeaderState extends State<BackHeader> {
  bool _isPressed = false;

  void _handleTapDown(TapDownDetails details) {
    setState(() => _isPressed = true);
  }

  void _handleTapUp(TapUpDetails details) {
    setState(() => _isPressed = false);
  }

  void _handleTapCancel() {
    setState(() => _isPressed = false);
  }

  void _handleTap() {
    if (widget.onBack != null) {
      widget.onBack!();
    } else {
      context.pop();
    }
  }

  /// Offset d'ombre selon l'état pressed
  Offset get _shadowOffset {
    if (_isPressed) return NeoBrutalTheme.shadowOffsetPressed;
    return NeoBrutalTheme.shadowOffsetSmall;
  }

  /// Translation quand pressé
  Offset get _pressedTranslation {
    if (!_isPressed) return Offset.zero;
    return Offset(
      NeoBrutalTheme.shadowOffsetSmall.dx - NeoBrutalTheme.shadowOffsetPressed.dx,
      NeoBrutalTheme.shadowOffsetSmall.dy - NeoBrutalTheme.shadowOffsetPressed.dy,
    );
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(
        horizontal: NeoBrutalTheme.paddingL,
        vertical: NeoBrutalTheme.paddingM,
      ),
      child: Row(
        children: [
          // Bouton retour avec animation pressed
          GestureDetector(
            onTapDown: _handleTapDown,
            onTapUp: _handleTapUp,
            onTapCancel: _handleTapCancel,
            onTap: _handleTap,
            child: AnimatedContainer(
              duration: NeoBrutalTheme.animationDurationFast,
              curve: NeoBrutalTheme.animationCurve,
              width: 40,
              height: 40,
              transform: Matrix4.translationValues(
                _pressedTranslation.dx,
                _pressedTranslation.dy,
                0,
              ),
              decoration: BoxDecoration(
                color: AppColors.white,
                borderRadius: BorderRadius.circular(NeoBrutalTheme.borderRadiusSmall),
                border: Border.all(
                  color: AppColors.border,
                  width: NeoBrutalTheme.borderWidthThin,
                ),
                boxShadow: [
                  BoxShadow(
                    color: AppColors.shadow,
                    offset: _shadowOffset,
                    blurRadius: 0,
                    spreadRadius: 0,
                  ),
                ],
              ),
              child: const Icon(
                Icons.arrow_back,
                color: AppColors.border,
                size: 20,
              ),
            ),
          ),
          const SizedBox(width: NeoBrutalTheme.paddingM),
          // Titre
          Expanded(
            child: Text(
              widget.title,
              style: Theme.of(context).textTheme.titleLarge?.copyWith(
                color: AppColors.border,
              ),
            ),
          ),
          // Action optionnelle ou espace pour équilibrer
          if (widget.action != null) widget.action!,
          if (widget.action == null) const SizedBox(width: 40),
        ],
      ),
    );
  }
}
