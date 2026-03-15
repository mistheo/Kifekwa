import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:google_fonts/google_fonts.dart';

import '../../../../core/theme/app_colors.dart';
import '../../../../core/theme/neo_brutal_theme.dart';
import '../../../../core/widgets/neo_card.dart';
import '../../../../router/route_paths.dart';
import '../../data/event_providers.dart';
import '../../data/models/period_response.dart';
import '../../data/period_providers.dart';
import '../../domain/calendar_item.dart';
import '../../domain/french_holidays.dart';
import 'day_cell.dart';

/// Vue mensuelle du calendrier.
///
/// Affiche une grille 7x6 avec les jours du mois courant
/// et les jours adjacents en opacite reduite.
class MonthView extends ConsumerWidget {
  const MonthView({
    super.key,
    required this.focusedDate,
    this.onDaySelected,
  });

  /// Date focalisee determinant le mois a afficher
  final DateTime focusedDate;

  /// Callback optionnel quand un jour est selectionne
  final ValueChanged<DateTime>? onDaySelected;

  /// Labels des jours de la semaine en francais (Lundi = premier jour)
  static const List<String> _weekdayLabels = [
    'L',
    'M',
    'M',
    'J',
    'V',
    'S',
    'D',
  ];

  /// Hauteur du header des jours de la semaine
  static const double _weekdayHeaderHeight = 36.0;

  /// Hauteur du separateur
  static const double _separatorHeight = 12.0;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final days = _generateMonthDays(focusedDate);
    final today = DateTime.now();
    final holidays = FrenchHolidays.getHolidaysForYear(focusedDate.year);
    final dateRange = DateRange.forMonth(focusedDate);
    final periodsAsync = ref.watch(periodsProvider(dateRange));

    return periodsAsync.when(
      data: (periodResponses) {
        final periods = periodResponses.map((p) => p.toPeriodItem()).toList();
        return _buildContent(context, days, today, holidays, periods);
      },
      loading: () => _buildContent(context, days, today, holidays, []),
      error: (error, stack) => _buildContent(context, days, today, holidays, []),
    );
  }

  Widget _buildContent(
    BuildContext context,
    List<DateTime> days,
    DateTime today,
    Set<DateTime> holidays,
    List<PeriodItem> periods,
  ) {
    return Padding(
      padding: const EdgeInsets.symmetric(
        horizontal: NeoBrutalTheme.paddingL,
        vertical: NeoBrutalTheme.paddingS,
      ),
      child: LayoutBuilder(
        builder: (context, constraints) {
          // Calcul de la taille des cellules basee sur l'espace disponible
          final availableWidth =
              constraints.maxWidth - (NeoBrutalTheme.paddingM * 2);
          final availableHeight = constraints.maxHeight -
              (NeoBrutalTheme.paddingM * 2) -
              _weekdayHeaderHeight -
              _separatorHeight -
              NeoBrutalTheme.paddingS;

          // Cellules basees sur le min entre largeur et hauteur disponibles
          final cellSizeFromWidth = availableWidth / 7;
          final cellSizeFromHeight = availableHeight / 6;
          final cellSize =
              cellSizeFromWidth < cellSizeFromHeight ? cellSizeFromWidth : cellSizeFromHeight;

          final gridHeight = cellSize * 6;
          final gridWidth = cellSize * 7;
          final totalHeight = gridHeight +
              _weekdayHeaderHeight +
              _separatorHeight +
              NeoBrutalTheme.paddingS;

          // Aligne en haut (pas centre)
          return Align(
            alignment: Alignment.topCenter,
            child: NeoCard(
              style: NeoCardStyle.flat,
              padding: const EdgeInsets.all(NeoBrutalTheme.paddingM),
              child: SizedBox(
                width: gridWidth,
                height: totalHeight,
                child: Column(
                  children: [
                    // Weekday header row
                    _buildWeekdayHeader(),
                    // Separateur visuel
                    _buildSeparator(),
                    // Calendar grid avec periodes integrees dans les cellules
                    SizedBox(
                      height: gridHeight,
                      child: _buildGrid(context, days, today, holidays, periods),
                    ),
                  ],
                ),
              ),
            ),
          );
        },
      ),
    );
  }

  Widget _buildWeekdayHeader() {
    return SizedBox(
      height: _weekdayHeaderHeight,
      child: Row(
        children: _weekdayLabels.map((label) {
          return Expanded(
            child: Center(
              child: Text(
                label,
                style: GoogleFonts.spaceMono(
                  fontSize: 13,
                  fontWeight: FontWeight.w700,
                  color: AppColors.border.withValues(alpha: 0.5),
                ),
              ),
            ),
          );
        }).toList(),
      ),
    );
  }

  Widget _buildSeparator() {
    return Container(
      height: _separatorHeight,
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Container(
        height: 1.5,
        decoration: BoxDecoration(
          color: AppColors.border.withValues(alpha: 0.12),
          borderRadius: BorderRadius.circular(1),
        ),
      ),
    );
  }

  Widget _buildGrid(
    BuildContext context,
    List<DateTime> days,
    DateTime today,
    Set<DateTime> holidays,
    List<PeriodItem> periods,
  ) {
    return GridView.builder(
      physics: const NeverScrollableScrollPhysics(),
      gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
        crossAxisCount: 7,
        childAspectRatio: 1.0, // Cellules carrees
      ),
      itemCount: 42,
      itemBuilder: (ctx, index) {
        final date = days[index];
        final isCurrentMonth = date.month == focusedDate.month;
        final isToday = _isSameDay(date, today);
        // Samedi = 6, Dimanche = 7
        final isWeekend = date.weekday >= 6;
        final isHoliday = holidays.contains(
          DateTime(date.year, date.month, date.day),
        );

        // Filtrer les periodes actives sur ce jour
        final dayPeriods = _getPeriodsForDay(date, periods);

        return DayCell(
          date: date,
          isCurrentMonth: isCurrentMonth,
          isToday: isToday,
          isWeekend: isWeekend,
          isHoliday: isHoliday,
          periods: dayPeriods,
          onTap: onDaySelected != null ? () => onDaySelected!(date) : null,
          onPeriodTap: (period) => context.go(RoutePaths.periodDetail(period.id)),
        );
      },
    );
  }

  /// Retourne les periodes actives pour un jour donne
  List<PeriodItem> _getPeriodsForDay(DateTime day, List<PeriodItem> periods) {
    final dayOnly = DateTime(day.year, day.month, day.day);

    return periods.where((period) {
      final periodStart = DateTime(
        period.startDate.year,
        period.startDate.month,
        period.startDate.day,
      );
      final periodEnd = DateTime(
        period.endDate.year,
        period.endDate.month,
        period.endDate.day,
      );

      return !dayOnly.isBefore(periodStart) && !dayOnly.isAfter(periodEnd);
    }).toList();
  }

  /// Genere les 42 jours a afficher (incluant les jours adjacents)
  List<DateTime> _generateMonthDays(DateTime month) {
    final firstDayOfMonth = DateTime(month.year, month.month, 1);

    // Calcul du premier jour a afficher (lundi de la semaine contenant le 1er)
    // DateTime.weekday: 1 = Lundi, 7 = Dimanche
    final daysToSubtract = (firstDayOfMonth.weekday - 1) % 7;
    final firstDisplayedDay = firstDayOfMonth.subtract(
      Duration(days: daysToSubtract),
    );

    return List.generate(42, (index) {
      return firstDisplayedDay.add(Duration(days: index));
    });
  }

  bool _isSameDay(DateTime a, DateTime b) {
    return a.year == b.year && a.month == b.month && a.day == b.day;
  }
}
