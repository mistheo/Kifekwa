import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../../../../core/theme/app_colors.dart';
import '../../../../core/theme/neo_brutal_theme.dart';
import '../../domain/calendar_item.dart';

/// Cellule representant un jour dans la vue mensuelle.
///
/// Affiche le numero du jour avec:
/// - Fond blanc uniforme pour tous les jours
/// - Texte leger pour les jours adjacents (hors mois)
/// - Texte skyBlue pour les week-ends
/// - Texte coral pour les jours feries
/// - Bordure hotPink pour le jour actuel
/// - Fond skyBlue leger au tap
/// - Indicateurs de periodes en bas de la cellule
class DayCell extends StatefulWidget {
  const DayCell({
    super.key,
    required this.date,
    required this.isCurrentMonth,
    required this.isToday,
    required this.isWeekend,
    this.isHoliday = false,
    this.periods = const [],
    this.onTap,
    this.onPeriodTap,
  });

  /// Date representee par cette cellule
  final DateTime date;

  /// Si true, le jour appartient au mois actuellement affiche
  final bool isCurrentMonth;

  /// Si true, ce jour est aujourd'hui
  final bool isToday;

  /// Si true, ce jour est un samedi ou dimanche
  final bool isWeekend;

  /// Si true, ce jour est un jour ferie
  final bool isHoliday;

  /// Periodes actives sur ce jour
  final List<PeriodItem> periods;

  /// Callback optionnel au tap sur la cellule
  final VoidCallback? onTap;

  /// Callback optionnel au tap sur une periode
  final void Function(PeriodItem)? onPeriodTap;

  @override
  State<DayCell> createState() => _DayCellState();
}

class _DayCellState extends State<DayCell> {
  bool _isPressed = false;

  /// Epaisseur de la bordure pour aujourd'hui
  static const double _todayBorderWidth = 2.5;

  void _handleTapDown(TapDownDetails details) {
    if (widget.onTap != null) {
      setState(() => _isPressed = true);
    }
  }

  void _handleTapUp(TapUpDetails details) {
    setState(() => _isPressed = false);
  }

  void _handleTapCancel() {
    setState(() => _isPressed = false);
  }

  /// Nombre maximum d'indicateurs de periodes affichés
  static const int _maxPeriodIndicators = 3;

  /// Hauteur d'un indicateur de période
  static const double _periodIndicatorHeight = 4.0;

  @override
  Widget build(BuildContext context) {
    final backgroundColor = _getBackgroundColor();
    final textColor = _getTextColor();

    return GestureDetector(
      onTapDown: _handleTapDown,
      onTapUp: _handleTapUp,
      onTapCancel: _handleTapCancel,
      onTap: widget.onTap,
      behavior: HitTestBehavior.opaque,
      child: AnimatedContainer(
        duration: NeoBrutalTheme.animationDurationFast,
        curve: NeoBrutalTheme.animationCurve,
        decoration: BoxDecoration(
          color: backgroundColor,
          border: widget.isToday
              ? Border.all(
                  color: AppColors.hotPink,
                  width: _todayBorderWidth,
                )
              : null,
          borderRadius: widget.isToday
              ? BorderRadius.circular(NeoBrutalTheme.borderRadiusSmall)
              : null,
        ),
        child: Column(
          children: [
            // Numero du jour (centre verticalement dans l'espace restant)
            Expanded(
              child: Center(
                child: Text(
                  widget.date.day.toString(),
                  style: GoogleFonts.spaceMono(
                    fontSize: 14,
                    fontWeight: widget.isToday || widget.isHoliday
                        ? FontWeight.w700
                        : FontWeight.w500,
                    color: textColor,
                  ),
                ),
              ),
            ),
            // Indicateurs de periodes en bas
            if (widget.periods.isNotEmpty) _buildPeriodIndicators(),
          ],
        ),
      ),
    );
  }

  /// Construit les indicateurs de periodes (barres colorees en bas)
  Widget _buildPeriodIndicators() {
    final visiblePeriods = widget.periods.take(_maxPeriodIndicators).toList();
    final hasMore = widget.periods.length > _maxPeriodIndicators;

    return Padding(
      padding: const EdgeInsets.only(
        left: 2,
        right: 2,
        bottom: 3,
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          ...visiblePeriods.map((period) => _buildPeriodBar(period)),
          if (hasMore) _buildMoreIndicator(),
        ],
      ),
    );
  }

  /// Construit une barre coloree pour une periode
  Widget _buildPeriodBar(PeriodItem period) {
    return GestureDetector(
      onTap: widget.onPeriodTap != null
          ? () => widget.onPeriodTap!(period)
          : null,
      child: Container(
        height: _periodIndicatorHeight,
        margin: const EdgeInsets.only(top: 1),
        decoration: BoxDecoration(
          color: period.color,
          borderRadius: BorderRadius.circular(2),
          border: Border.all(
            color: AppColors.border.withValues(alpha: 0.3),
            width: 0.5,
          ),
        ),
      ),
    );
  }

  /// Indicateur "+N" quand il y a plus de periodes que le max
  Widget _buildMoreIndicator() {
    final hiddenCount = widget.periods.length - _maxPeriodIndicators;
    return Container(
      height: _periodIndicatorHeight,
      margin: const EdgeInsets.only(top: 1),
      alignment: Alignment.center,
      child: Text(
        '+$hiddenCount',
        style: GoogleFonts.spaceMono(
          fontSize: 6,
          fontWeight: FontWeight.w700,
          color: AppColors.border.withValues(alpha: 0.5),
        ),
      ),
    );
  }

  Color _getBackgroundColor() {
    // Effet tap : fond skyBlue tres leger
    if (_isPressed) {
      return AppColors.skyBlue.withValues(alpha: 0.2);
    }
    // Fond blanc uniforme pour tous les jours
    return AppColors.white;
  }

  Color _getTextColor() {
    // Jours hors mois : tres leger
    if (!widget.isCurrentMonth) {
      return AppColors.border.withValues(alpha: 0.25);
    }
    // Jour ferie : coral
    if (widget.isHoliday) {
      return AppColors.coral;
    }
    // Week-end : texte skyBlue
    if (widget.isWeekend) {
      return AppColors.skyBlue;
    }
    // Jour normal : noir standard
    return AppColors.border;
  }
}
