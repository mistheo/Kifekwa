import 'package:flutter/material.dart';

import '../theme/app_colors.dart';
import '../theme/neo_brutal_theme.dart';

/// Widget NeoChip - Chip de sélection néo-brutaliste.
///
/// Caractéristiques :
/// - Bordure 2px noire
/// - Border-radius 20px (pill)
/// - Ombre décalée 2px quand sélectionné
/// - Animation pressed avec ombre réduite à 1px et translation de 1px
/// - Mode small pour les grilles compactes
///
/// Exemple d'utilisation :
/// ```dart
/// NeoChip(
///   label: 'Toute la journée',
///   isSelected: _allDay,
///   color: AppColors.skyBlue,
///   onSelected: (selected) => setState(() => _allDay = selected),
/// )
///
/// // Mode small pour grilles
/// NeoChip(
///   label: '15 min',
///   isSelected: _selectedReminders.contains(15),
///   color: AppColors.peach,
///   small: true,
///   onSelected: (selected) => _toggleReminder(15),
/// )
///
/// // Avec icône (ex: supprimer un invité)
/// NeoChip(
///   label: 'Alice',
///   isSelected: true,
///   color: AppColors.lavender,
///   icon: Icons.close,
///   onSelected: (_) => _removeInvite('Alice'),
/// )
/// ```
class NeoChip extends StatefulWidget {
  const NeoChip({
    super.key,
    required this.label,
    this.isSelected = false,
    this.onSelected,
    this.color,
    this.enabled = true,
    this.small = false,
    this.icon,
  });

  /// Texte affiché dans le chip
  final String label;

  /// État sélectionné du chip
  final bool isSelected;

  /// Callback appelé quand l'état change (si null, le chip n'est pas interactif)
  final ValueChanged<bool>? onSelected;

  /// Couleur de fond quand sélectionné (défaut: AppColors.skyBlue)
  final Color? color;

  /// Si false, le chip est affiché en état disabled (opacity 0.5)
  final bool enabled;

  /// Mode compact pour les grilles (padding et font réduits)
  final bool small;

  /// Icône optionnelle affichée après le label (ex: Icons.close)
  final IconData? icon;

  @override
  State<NeoChip> createState() => _NeoChipState();
}

class _NeoChipState extends State<NeoChip> {
  bool _isPressed = false;

  /// Détermine si le chip est interactif
  bool get _isClickable => widget.onSelected != null && widget.enabled;

  /// Padding selon le mode (standard ou small)
  EdgeInsets get _padding => widget.small
      ? const EdgeInsets.symmetric(horizontal: 10, vertical: 6)
      : const EdgeInsets.symmetric(horizontal: 16, vertical: 10);

  /// Taille de police selon le mode
  double get _fontSize => widget.small ? 11.0 : 13.0;

  /// Taille d'icône selon le mode
  double get _iconSize => widget.small ? 14.0 : 16.0;

  /// Couleur de fond effective
  Color get _backgroundColor => widget.isSelected
      ? (widget.color ?? AppColors.skyBlue)
      : AppColors.white;

  /// Offset d'ombre selon l'état
  Offset get _shadowOffset {
    // Pas d'ombre si disabled ou non sélectionné
    if (!widget.enabled || !widget.isSelected) return Offset.zero;
    // Ombre réduite si pressé
    if (_isPressed) return NeoBrutalTheme.shadowOffsetPressed;
    // Ombre small par défaut quand sélectionné
    return NeoBrutalTheme.shadowOffsetSmall;
  }

  /// Translation quand pressé (simule l'enfoncement)
  Offset get _pressedTranslation {
    // Pas de translation si non pressé ou non sélectionné
    if (!_isPressed || !widget.isSelected) return Offset.zero;
    // Translation = différence entre ombre normale et pressée
    return Offset(
      NeoBrutalTheme.shadowOffsetSmall.dx -
          NeoBrutalTheme.shadowOffsetPressed.dx,
      NeoBrutalTheme.shadowOffsetSmall.dy -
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

  void _handleTap() {
    if (!_isClickable) return;
    widget.onSelected?.call(!widget.isSelected);
  }

  @override
  Widget build(BuildContext context) {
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

    // Décoration du chip
    final decoration = BoxDecoration(
      color: _backgroundColor,
      borderRadius: NeoBrutalTheme.radiusPill,
      border: Border.all(
        color: effectiveBorderColor,
        width: NeoBrutalTheme.borderWidthThin,
      ),
      boxShadow: boxShadow,
    );

    // Contenu du chip (label + icône optionnelle)
    Widget chipContent = AnimatedContainer(
      duration: NeoBrutalTheme.animationDurationFast,
      curve: NeoBrutalTheme.animationCurve,
      padding: _padding,
      decoration: decoration,
      transform: Matrix4.translationValues(
        _pressedTranslation.dx,
        _pressedTranslation.dy,
        0,
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            widget.label,
            style: TextStyle(
              fontSize: _fontSize,
              fontWeight: FontWeight.w700,
              color: AppColors.border,
            ),
          ),
          if (widget.icon != null) ...[
            SizedBox(width: widget.small ? 4 : 6),
            Icon(
              widget.icon,
              size: _iconSize,
              color: AppColors.border,
            ),
          ],
        ],
      ),
    );

    // Wrap avec Opacity si disabled
    if (!widget.enabled) {
      chipContent = Opacity(
        opacity: 0.5,
        child: chipContent,
      );
    }

    // Wrap avec GestureDetector si cliquable
    if (_isClickable) {
      chipContent = GestureDetector(
        onTapDown: _handleTapDown,
        onTapUp: _handleTapUp,
        onTapCancel: _handleTapCancel,
        onTap: _handleTap,
        child: chipContent,
      );
    }

    return chipContent;
  }
}
