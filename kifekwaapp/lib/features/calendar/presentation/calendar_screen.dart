import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/neo_fab.dart';
import '../../shared/modals/create_chooser_sheet.dart';
import '../domain/calendar_view_mode.dart';
import 'widgets/calendar_header.dart';
import 'widgets/calendar_list_view.dart';
import 'widgets/month_view.dart';
import 'widgets/week_view.dart';

/// Ecran principal du calendrier.
///
/// Affiche le header de navigation et le contenu du calendrier
/// selon le mode de vue selectionne (semaine, mois, liste).
class CalendarScreen extends StatefulWidget {
  const CalendarScreen({super.key});

  @override
  State<CalendarScreen> createState() => _CalendarScreenState();
}

class _CalendarScreenState extends State<CalendarScreen> {
  /// Date actuellement focalisee (determine le mois/annee affiches)
  DateTime _focusedDate = DateTime.now();

  /// Mode de vue actuel
  CalendarViewMode _viewMode = CalendarViewMode.month;

  /// Navigue au mois precedent
  void _goToPrevious() {
    setState(() {
      _focusedDate = DateTime(
        _focusedDate.year,
        _focusedDate.month - 1,
        1,
      );
    });
  }

  /// Navigue au mois suivant
  void _goToNext() {
    setState(() {
      _focusedDate = DateTime(
        _focusedDate.year,
        _focusedDate.month + 1,
        1,
      );
    });
  }

  /// Revient a aujourd'hui
  void _goToToday() {
    setState(() {
      _focusedDate = DateTime.now();
    });
  }

  /// Change le mode de vue
  void _onViewModeChanged(CalendarViewMode mode) {
    setState(() {
      _viewMode = mode;
    });
  }

  /// Change la date focalisee (depuis le picker)
  void _onDateSelected(DateTime date) {
    setState(() {
      _focusedDate = date;
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.cream,
      floatingActionButton: NeoFAB(
        onPressed: () => showCreateChooserSheet(context),
      ),
      body: SafeArea(
        child: Column(
          children: [
            // Header du calendrier
            CalendarHeader(
              focusedDate: _focusedDate,
              viewMode: _viewMode,
              onPrevious: _goToPrevious,
              onNext: _goToNext,
              onToday: _goToToday,
              onViewModeChanged: _onViewModeChanged,
              onDateSelected: _onDateSelected,
            ),
            // Contenu du calendrier selon le mode de vue
            Expanded(
              child: _buildCalendarContent(),
            ),
          ],
        ),
      ),
    );
  }

  /// Construit le contenu du calendrier selon le mode de vue
  Widget _buildCalendarContent() {
    return switch (_viewMode) {
      CalendarViewMode.week => WeekView(
          focusedDate: _focusedDate,
          onDaySelected: _onDateSelected,
        ),
      CalendarViewMode.month => MonthView(
          focusedDate: _focusedDate,
          onDaySelected: _onDateSelected,
        ),
      CalendarViewMode.list => CalendarListView(
          focusedDate: _focusedDate,
        ),
    };
  }

}
