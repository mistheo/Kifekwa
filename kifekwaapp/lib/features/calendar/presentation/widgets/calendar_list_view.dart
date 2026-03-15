import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:intl/intl.dart';

import '../../../../core/theme/app_colors.dart';
import '../../../../core/theme/neo_brutal_theme.dart';
import '../../data/event_providers.dart';
import '../../data/models/event_response.dart';
import '../../data/models/period_response.dart';
import '../../data/period_providers.dart';
import '../../domain/calendar_item.dart';
import 'event_list_tile.dart';
import 'period_list_tile.dart';

/// Vue liste du calendrier.
///
/// Affiche une liste chronologique melangee d'evenements et de periodes.
/// Les elements sont groupes par jour avec des separateurs de date.
class CalendarListView extends ConsumerWidget {
  const CalendarListView({
    super.key,
    required this.focusedDate,
    this.onEventTap,
    this.onPeriodTap,
  });

  /// Date focalisee determinant le mois a afficher
  final DateTime focusedDate;

  /// Callback au tap sur un evenement
  final void Function(EventItem event)? onEventTap;

  /// Callback au tap sur une periode
  final void Function(PeriodItem period)? onPeriodTap;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final dateRange = DateRange.forMonth(focusedDate);
    final eventsAsync = ref.watch(eventsProvider(dateRange));
    final periodsAsync = ref.watch(periodsProvider(dateRange));

    return eventsAsync.when(
      data: (eventResponses) => periodsAsync.when(
        data: (periodResponses) {
          final items = _mergeAndSortItems(eventResponses, periodResponses);
          return _buildContent(context, items);
        },
        loading: () {
          final items = _mergeAndSortItems(eventResponses, []);
          return _buildContent(context, items);
        },
        error: (error, stack) {
          final items = _mergeAndSortItems(eventResponses, []);
          return _buildContent(context, items);
        },
      ),
      loading: () => periodsAsync.when(
        data: (periodResponses) {
          final items = _mergeAndSortItems([], periodResponses);
          return _buildContent(context, items);
        },
        loading: () => _buildLoadingState(),
        error: (error, stack) => _buildLoadingState(),
      ),
      error: (error, stack) => periodsAsync.when(
        data: (periodResponses) {
          final items = _mergeAndSortItems([], periodResponses);
          return _buildContent(context, items);
        },
        loading: () => _buildErrorState(error),
        error: (e, s) => _buildErrorState(error),
      ),
    );
  }

  /// Fusionne et trie les events et periods
  List<CalendarItem> _mergeAndSortItems(
    List<EventResponse> eventResponses,
    List<PeriodResponse> periodResponses,
  ) {
    final firstDay = DateTime(focusedDate.year, focusedDate.month, 1);
    final lastDay = DateTime(focusedDate.year, focusedDate.month + 1, 0);

    final items = <CalendarItem>[
      ...eventResponses.map((e) => e.toEventItem()),
      ...periodResponses.map((p) => p.toPeriodItem()),
    ];

    // Filtre pour garder seulement les items du mois
    items.removeWhere((item) =>
        item.sortDate.isBefore(firstDay) || item.sortDate.isAfter(lastDay));

    // Trie chronologiquement
    items.sort((a, b) => a.sortDate.compareTo(b.sortDate));

    return items;
  }

  Widget _buildContent(BuildContext context, List<CalendarItem> items) {
    if (items.isEmpty) {
      return _buildEmptyState();
    }

    // Groupe les items par jour
    final groupedItems = _groupByDay(items);

    return ListView.builder(
      padding: const EdgeInsets.symmetric(
        horizontal: NeoBrutalTheme.paddingL,
        vertical: NeoBrutalTheme.paddingS,
      ),
      itemCount: groupedItems.length,
      itemBuilder: (context, index) {
        final entry = groupedItems.entries.elementAt(index);
        return _buildDaySection(context, entry.key, entry.value);
      },
    );
  }

  Widget _buildLoadingState() {
    return const Center(
      child: CircularProgressIndicator(),
    );
  }

  Widget _buildErrorState(Object error) {
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(
            Icons.error_outline,
            size: 48,
            color: AppColors.coral.withValues(alpha: 0.7),
          ),
          const SizedBox(height: NeoBrutalTheme.paddingM),
          Text(
            'Erreur de chargement',
            style: GoogleFonts.spaceMono(
              fontSize: 14,
              color: AppColors.border.withValues(alpha: 0.5),
            ),
          ),
        ],
      ),
    );
  }

  /// Construit l'etat vide quand il n'y a pas d'elements
  Widget _buildEmptyState() {
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(
            Icons.event_busy,
            size: 48,
            color: AppColors.border.withValues(alpha: 0.3),
          ),
          const SizedBox(height: NeoBrutalTheme.paddingM),
          Text(
            'Aucun evenement ce mois',
            style: GoogleFonts.spaceMono(
              fontSize: 14,
              color: AppColors.border.withValues(alpha: 0.5),
            ),
          ),
        ],
      ),
    );
  }

  /// Construit une section pour un jour donne
  Widget _buildDaySection(
    BuildContext context,
    DateTime date,
    List<CalendarItem> items,
  ) {
    final today = DateTime.now();
    final isToday = _isSameDay(date, today);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Separateur de jour
        _buildDaySeparator(date, isToday),
        // Liste des items pour ce jour
        ...items.map((item) => _buildItemTile(item)),
        const SizedBox(height: NeoBrutalTheme.paddingM),
      ],
    );
  }

  /// Construit le separateur de jour
  Widget _buildDaySeparator(DateTime date, bool isToday) {
    final dayFormat = DateFormat('EEEE d MMMM', 'fr_FR');
    final dayText = dayFormat.format(date);

    return Padding(
      padding: const EdgeInsets.only(
        top: NeoBrutalTheme.paddingM,
        bottom: NeoBrutalTheme.paddingS,
      ),
      child: Row(
        children: [
          // Indicateur du jour courant
          if (isToday)
            Container(
              width: 8,
              height: 8,
              margin: const EdgeInsets.only(right: NeoBrutalTheme.paddingS),
              decoration: BoxDecoration(
                color: AppColors.hotPink,
                shape: BoxShape.circle,
                border: Border.all(
                  color: AppColors.border,
                  width: 1.5,
                ),
              ),
            ),
          // Texte du jour
          Text(
            isToday ? "Aujourd'hui" : _capitalizeFirst(dayText),
            style: GoogleFonts.syne(
              fontSize: 14,
              fontWeight: FontWeight.w700,
              color: isToday ? AppColors.hotPink : AppColors.border,
            ),
          ),
          const SizedBox(width: NeoBrutalTheme.paddingM),
          // Ligne separatrice
          Expanded(
            child: Container(
              height: 1.5,
              color: AppColors.border.withValues(alpha: 0.12),
            ),
          ),
        ],
      ),
    );
  }

  /// Construit un tile pour un item (event ou period)
  Widget _buildItemTile(CalendarItem item) {
    Widget tile;

    if (item.isEvent) {
      final event = item as EventItem;
      tile = EventListTile(
        event: event,
        onTap: onEventTap != null ? () => onEventTap!(event) : null,
      );
    } else {
      final period = item as PeriodItem;
      tile = PeriodListTile(
        period: period,
        onTap: onPeriodTap != null ? () => onPeriodTap!(period) : null,
      );
    }

    return Padding(
      padding: const EdgeInsets.only(bottom: NeoBrutalTheme.paddingS),
      child: tile,
    );
  }

  /// Groupe les items par jour
  Map<DateTime, List<CalendarItem>> _groupByDay(List<CalendarItem> items) {
    final grouped = <DateTime, List<CalendarItem>>{};

    for (final item in items) {
      final dayKey = DateTime(
        item.sortDate.year,
        item.sortDate.month,
        item.sortDate.day,
      );

      grouped.putIfAbsent(dayKey, () => []).add(item);
    }

    // Trie les jours chronologiquement
    final sortedKeys = grouped.keys.toList()..sort();
    return {for (final key in sortedKeys) key: grouped[key]!};
  }

  /// Compare si deux dates sont le meme jour
  bool _isSameDay(DateTime a, DateTime b) {
    return a.year == b.year && a.month == b.month && a.day == b.day;
  }

  /// Met en majuscule la premiere lettre
  String _capitalizeFirst(String text) {
    if (text.isEmpty) return text;
    return text[0].toUpperCase() + text.substring(1);
  }
}
