import 'package:flutter/material.dart';

import '../theme/app_colors.dart';
import '../theme/neo_brutal_theme.dart';

/// Widget NeoBadge - Pastille de notification néo-brutaliste.
///
/// Affiche un compteur positionné en haut à droite d'un élément enfant.
///
/// Caractéristiques :
/// - Fond coral (ou couleur personnalisée)
/// - Bordure 2px noire
/// - Border-radius circulaire (999px)
/// - Ombre décalée 2px
/// - Police Space Mono 10px bold
///
/// Exemple d'utilisation :
/// ```dart
/// // Badge avec compteur sur une icône
/// NeoBadge(
///   count: 5,
///   child: Icon(Icons.notifications_outlined),
/// )
///
/// // Badge personnalisé
/// NeoBadge(
///   count: 99,
///   color: AppColors.hotPink,
///   child: Icon(Icons.mail_outline),
/// )
///
/// // Badge conditionnel
/// NeoBadge(
///   count: unreadCount,
///   showBadge: unreadCount > 0,
///   child: Icon(Icons.inbox),
/// )
/// ```
class NeoBadge extends StatelessWidget {
  const NeoBadge({
    super.key,
    required this.child,
    this.count,
    this.showBadge = true,
    this.color,
    this.offset,
  });

  /// Widget sur lequel positionner le badge
  final Widget child;

  /// Nombre à afficher dans le badge (null ou <= 0 = pas de badge)
  final int? count;

  /// Si false, le badge n'est pas affiché même si count > 0
  final bool showBadge;

  /// Couleur de fond du badge (défaut: AppColors.coral)
  final Color? color;

  /// Offset de positionnement du badge (défaut: top-right avec -4, -4)
  final Offset? offset;

  /// Détermine si le badge doit être affiché
  bool get _shouldShowBadge =>
      showBadge && count != null && count! > 0;

  /// Texte à afficher (9+ si > 9)
  String get _displayText =>
      count != null && count! > 9 ? '9+' : '${count ?? 0}';

  @override
  Widget build(BuildContext context) {
    if (!_shouldShowBadge) {
      return child;
    }

    final effectiveOffset = offset ?? const Offset(-4, -4);
    final effectiveColor = color ?? AppColors.coral;

    return Stack(
      clipBehavior: Clip.none,
      children: [
        child,
        Positioned(
          right: effectiveOffset.dx,
          top: effectiveOffset.dy,
          child: Container(
            constraints: const BoxConstraints(
              minWidth: 18,
              minHeight: 18,
            ),
            padding: const EdgeInsets.symmetric(
              horizontal: 4,
              vertical: 2,
            ),
            decoration: BoxDecoration(
              color: effectiveColor,
              borderRadius: NeoBrutalTheme.radiusRound,
              border: Border.all(
                color: AppColors.border,
                width: NeoBrutalTheme.borderWidthThin,
              ),
              boxShadow: NeoBrutalTheme.boxShadowSmall,
            ),
            child: Text(
              _displayText,
              textAlign: TextAlign.center,
              style: const TextStyle(
                fontSize: 10,
                fontWeight: FontWeight.w700,
                color: AppColors.border,
                height: 1,
              ),
            ),
          ),
        ),
      ],
    );
  }
}
