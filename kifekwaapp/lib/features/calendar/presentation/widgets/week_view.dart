import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:google_fonts/google_fonts.dart';

import '../../../../core/theme/app_colors.dart';
import '../../../../core/theme/neo_brutal_theme.dart';
import '../../../../router/route_paths.dart';
import '../../data/event_providers.dart';
import '../../data/models/event_response.dart';
import '../../data/models/period_response.dart';
import '../../data/period_providers.dart';
import '../../domain/calendar_item.dart';
import 'period_banner.dart';
import 'week_event_tile.dart';

/// Vue semaine du calendrier avec grille horaire.
///
/// Affiche une grille avec:
/// - Header fixe: 7 colonnes avec labels jours et numeros
/// - Bannieres de periodes en haut
/// - Grille scrollable: heures sur Y, jours sur X
/// - Evenements positionnes selon leur horaire
class WeekView extends ConsumerWidget {
  const WeekView({
    super.key,
    required this.focusedDate,
    this.onDaySelected,
  });

  /// Date focalisee (determine la semaine a afficher)
  final DateTime focusedDate;

  /// Callback quand un jour est selectionne
  final ValueChanged<DateTime>? onDaySelected;

  // ============================================================
  // Constantes de la grille
  // ============================================================

  /// Hauteur d'une heure en pixels
  static const double hourHeight = 60.0;

  /// Largeur de la colonne des heures
  static const double hourLabelWidth = 48.0;

  /// Hauteur du header des jours
  static const double headerHeight = 60.0;

  /// Hauteur de la zone des bannieres de periodes
  static const double periodBannerZoneHeight = 40.0;

  /// Premiere heure affichee
  static const int startHour = 0;

  /// Derniere heure affichee
  static const int endHour = 24;

  /// Labels des jours de la semaine
  static const List<String> _weekdayLabels = [
    'L',
    'M',
    'M',
    'J',
    'V',
    'S',
    'D',
  ];

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final weekDays = _generateWeekDays(focusedDate);
    final today = DateTime.now();
    final dateRange = DateRange.forWeek(focusedDate);

    final eventsAsync = ref.watch(eventsProvider(dateRange));
    final periodsAsync = ref.watch(periodsProvider(dateRange));

    return eventsAsync.when(
      data: (eventResponses) => periodsAsync.when(
        data: (periodResponses) {
          final events = eventResponses.map((e) => e.toEventItem()).toList();
          final periods = periodResponses.map((p) => p.toPeriodItem()).toList();
          return _buildContent(context, weekDays, today, events, periods);
        },
        loading: () => _buildContent(context, weekDays, today,
            eventResponses.map((e) => e.toEventItem()).toList(), []),
        error: (error, stack) => _buildContent(context, weekDays, today,
            eventResponses.map((e) => e.toEventItem()).toList(), []),
      ),
      loading: () => periodsAsync.when(
        data: (periodResponses) => _buildContent(context, weekDays, today, [],
            periodResponses.map((p) => p.toPeriodItem()).toList()),
        loading: () => _buildContent(context, weekDays, today, [], []),
        error: (error, stack) => _buildContent(context, weekDays, today, [], []),
      ),
      error: (error, stack) => periodsAsync.when(
        data: (periodResponses) => _buildContent(context, weekDays, today, [],
            periodResponses.map((p) => p.toPeriodItem()).toList()),
        loading: () => _buildContent(context, weekDays, today, [], []),
        error: (e, s) => _buildContent(context, weekDays, today, [], []),
      ),
    );
  }

  Widget _buildContent(
    BuildContext context,
    List<DateTime> weekDays,
    DateTime today,
    List<EventItem> events,
    List<PeriodItem> periods,
  ) {
    return Column(
      children: [
        // Header fixe avec jours et bannieres periodes
        _buildHeader(context, weekDays, today, periods),
        // Grille horaire scrollable
        Expanded(
          child: _buildTimeGrid(context, weekDays, today, events),
        ),
      ],
    );
  }

  /// Genere les 7 jours de la semaine contenant la date focalisee
  List<DateTime> _generateWeekDays(DateTime date) {
    // Trouver le lundi de cette semaine
    // DateTime.weekday: 1 = Lundi, 7 = Dimanche
    final daysFromMonday = (date.weekday - 1) % 7;
    final monday = DateTime(date.year, date.month, date.day)
        .subtract(Duration(days: daysFromMonday));

    return List.generate(7, (index) => monday.add(Duration(days: index)));
  }

  /// Construit le header avec les jours et les bannieres de periodes
  Widget _buildHeader(
    BuildContext context,
    List<DateTime> weekDays,
    DateTime today,
    List<PeriodItem> periods,
  ) {
    return Container(
      decoration: BoxDecoration(
        color: AppColors.white,
        border: Border(
          bottom: BorderSide(
            color: AppColors.border.withValues(alpha: 0.15),
            width: 1.5,
          ),
        ),
      ),
      child: Column(
        children: [
          // Ligne des jours
          SizedBox(
            height: headerHeight,
            child: Row(
              children: [
                // Espace pour la colonne des heures
                SizedBox(width: hourLabelWidth),
                // 7 colonnes de jours
                ...weekDays.map((day) => _buildDayHeaderCell(context, day, today)),
              ],
            ),
          ),
          // Bannieres de periodes
          if (periods.isNotEmpty)
            SizedBox(
              height: periodBannerZoneHeight,
              child: Row(
                children: [
                  SizedBox(width: hourLabelWidth),
                  ...weekDays.map((day) {
                    final dayPeriods = periods
                        .where((p) =>
                            !day.isBefore(p.startDate) &&
                            !day.isAfter(p.endDate))
                        .toList();
                    return Expanded(
                      child: PeriodBannerStack(
                        periods: dayPeriods,
                        compact: true,
                        maxVisible: 2,
                        onPeriodTap: (period) =>
                            context.go(RoutePaths.periodDetail(period.id)),
                      ),
                    );
                  }),
                ],
              ),
            ),
        ],
      ),
    );
  }

  /// Construit une cellule du header pour un jour
  Widget _buildDayHeaderCell(BuildContext context, DateTime day, DateTime today) {
    final isToday = _isSameDay(day, today);
    final isWeekend = day.weekday >= 6;
    final dayIndex = day.weekday - 1; // 0-indexed

    return Expanded(
      child: GestureDetector(
        onTap: onDaySelected != null ? () => onDaySelected!(day) : null,
        child: Container(
          decoration: BoxDecoration(
            color: isWeekend
                ? AppColors.lavender.withValues(alpha: 0.1)
                : Colors.transparent,
          ),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              // Label du jour (L, M, M...)
              Text(
                _weekdayLabels[dayIndex],
                style: GoogleFonts.spaceMono(
                  fontSize: 12,
                  fontWeight: FontWeight.w700,
                  color: AppColors.border.withValues(alpha: 0.5),
                ),
              ),
              const SizedBox(height: 4),
              // Numero du jour avec cercle si aujourd'hui
              Container(
                width: 32,
                height: 32,
                decoration: isToday
                    ? BoxDecoration(
                        color: AppColors.hotPink,
                        shape: BoxShape.circle,
                        border: Border.all(
                          color: AppColors.border,
                          width: 2,
                        ),
                      )
                    : null,
                child: Center(
                  child: Text(
                    '${day.day}',
                    style: GoogleFonts.spaceMono(
                      fontSize: 16,
                      fontWeight: FontWeight.w700,
                      color: isToday ? AppColors.white : AppColors.border,
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  /// Construit la grille horaire scrollable
  Widget _buildTimeGrid(
    BuildContext context,
    List<DateTime> weekDays,
    DateTime today,
    List<EventItem> events,
  ) {
    final totalHeight = (endHour - startHour) * hourHeight;

    return SingleChildScrollView(
      child: SizedBox(
        height: totalHeight,
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Colonne des heures
            _buildHourLabels(),
            // Colonnes des jours avec evenements
            ...weekDays.map((day) {
              final dayEvents = events
                  .where((e) => _isSameDay(e.startDateTime, day))
                  .toList();
              return _buildDayColumn(context, day, today, dayEvents);
            }),
          ],
        ),
      ),
    );
  }

  /// Construit la colonne des labels d'heures
  Widget _buildHourLabels() {
    return SizedBox(
      width: hourLabelWidth,
      child: Stack(
        children: List.generate(endHour - startHour, (index) {
          final hour = startHour + index;
          return Positioned(
            top: index * hourHeight - 6, // -6 pour centrer verticalement
            left: 0,
            right: 0,
            child: Padding(
              padding: const EdgeInsets.symmetric(
                horizontal: NeoBrutalTheme.paddingXS,
              ),
              child: Text(
                '${hour.toString().padLeft(2, '0')}:00',
                style: GoogleFonts.spaceMono(
                  fontSize: 11,
                  fontWeight: FontWeight.w500,
                  color: AppColors.border.withValues(alpha: 0.4),
                ),
                textAlign: TextAlign.right,
              ),
            ),
          );
        }),
      ),
    );
  }

  /// Construit une colonne de jour avec ses evenements
  Widget _buildDayColumn(
    BuildContext context,
    DateTime day,
    DateTime today,
    List<EventItem> events,
  ) {
    final isToday = _isSameDay(day, today);
    final isWeekend = day.weekday >= 6;

    return Expanded(
      child: LayoutBuilder(
        builder: (context, constraints) {
          return Container(
            decoration: BoxDecoration(
              color: isWeekend
                  ? AppColors.lavender.withValues(alpha: 0.05)
                  : (isToday
                      ? AppColors.hotPink.withValues(alpha: 0.03)
                      : Colors.transparent),
              border: Border(
                left: BorderSide(
                  color: AppColors.border.withValues(alpha: 0.08),
                  width: 1,
                ),
              ),
            ),
            child: Stack(
              children: [
                // Lignes horizontales des heures
                ..._buildHourLines(),
                // Evenements positionnes
                OverlappingEventsLayout(
                  events: events,
                  dayStart: DateTime(day.year, day.month, day.day),
                  hourHeight: hourHeight,
                  columnWidth: constraints.maxWidth,
                  onEventTap: (event) =>
                      context.go(RoutePaths.eventDetail(event.id)),
                ),
              ],
            ),
          );
        },
      ),
    );
  }

  /// Construit les lignes horizontales pour chaque heure
  List<Widget> _buildHourLines() {
    return List.generate(endHour - startHour, (index) {
      return Positioned(
        top: index * hourHeight,
        left: 0,
        right: 0,
        child: Container(
          height: 1,
          color: AppColors.border.withValues(alpha: 0.08),
        ),
      );
    });
  }

  /// Verifie si deux dates sont le meme jour
  bool _isSameDay(DateTime a, DateTime b) {
    return a.year == b.year && a.month == b.month && a.day == b.day;
  }
}
