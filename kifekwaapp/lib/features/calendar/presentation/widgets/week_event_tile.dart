import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:intl/intl.dart';

import '../../../../core/theme/app_colors.dart';
import '../../../../core/theme/neo_brutal_theme.dart';
import '../../domain/calendar_item.dart';

/// Widget d'evenement positionne dans la grille horaire de la vue semaine.
///
/// Design:
/// - NeoCard style small avec couleur de l'evenement
/// - Titre tronque si petit
/// - Heure de debut
/// - Icone recurrence si applicable
class WeekEventTile extends StatefulWidget {
  const WeekEventTile({
    super.key,
    required this.event,
    this.onTap,
  });

  /// Evenement a afficher
  final EventItem event;

  /// Callback au tap (navigation vers EventDetailScreen)
  final VoidCallback? onTap;

  @override
  State<WeekEventTile> createState() => _WeekEventTileState();
}

class _WeekEventTileState extends State<WeekEventTile> {
  bool _isPressed = false;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTapDown: (_) => setState(() => _isPressed = true),
      onTapUp: (_) => setState(() => _isPressed = false),
      onTapCancel: () => setState(() => _isPressed = false),
      onTap: widget.onTap,
      child: AnimatedContainer(
        duration: NeoBrutalTheme.animationDurationFast,
        curve: NeoBrutalTheme.animationCurve,
        transform: Matrix4.translationValues(
          _isPressed ? NeoBrutalTheme.shadowOffsetSmall.dx : 0,
          _isPressed ? NeoBrutalTheme.shadowOffsetSmall.dy : 0,
          0,
        ),
        decoration: BoxDecoration(
          color: widget.event.color,
          borderRadius:
              BorderRadius.circular(NeoBrutalTheme.borderRadiusSmall),
          border: Border.all(
            color: AppColors.border,
            width: NeoBrutalTheme.borderWidthThin,
          ),
          boxShadow: [
            BoxShadow(
              color: AppColors.shadow,
              offset: _isPressed
                  ? Offset.zero
                  : NeoBrutalTheme.shadowOffsetSmall,
            ),
          ],
        ),
        padding: const EdgeInsets.all(NeoBrutalTheme.paddingXS),
        child: LayoutBuilder(
          builder: (context, constraints) {
            // Adapter le contenu selon la hauteur disponible
            final isCompact = constraints.maxHeight < 40;
            final isVeryCompact = constraints.maxHeight < 25;

            return Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                // Heure de debut (sauf si tres compact)
                if (!isVeryCompact) _buildTimeText(isCompact),
                if (!isVeryCompact && !isCompact)
                  const SizedBox(height: 2),
                // Titre
                Expanded(
                  child: _buildTitle(isCompact, isVeryCompact),
                ),
                // Icone recurrence (sauf si compact)
                if (widget.event.isRecurring && !isCompact)
                  _buildRecurrenceIndicator(),
              ],
            );
          },
        ),
      ),
    );
  }

  /// Texte de l'heure de debut
  Widget _buildTimeText(bool isCompact) {
    final timeFormat = DateFormat('HH:mm', 'fr_FR');
    final timeText = widget.event.isAllDay
        ? 'Journee'
        : timeFormat.format(widget.event.startDateTime);

    return Text(
      timeText,
      style: GoogleFonts.spaceMono(
        fontSize: isCompact ? 8 : 10,
        fontWeight: FontWeight.w500,
        color: AppColors.border.withValues(alpha: 0.7),
      ),
    );
  }

  /// Titre de l'evenement
  Widget _buildTitle(bool isCompact, bool isVeryCompact) {
    return Text(
      widget.event.title,
      style: GoogleFonts.spaceMono(
        fontSize: isVeryCompact ? 9 : (isCompact ? 10 : 11),
        fontWeight: FontWeight.w700,
        color: AppColors.border,
        height: 1.2,
      ),
      maxLines: isVeryCompact ? 1 : (isCompact ? 1 : 2),
      overflow: TextOverflow.ellipsis,
    );
  }

  /// Indicateur de recurrence
  Widget _buildRecurrenceIndicator() {
    return Align(
      alignment: Alignment.bottomRight,
      child: Text(
        '\u21BB', // Symbole de recurrence
        style: GoogleFonts.spaceMono(
          fontSize: 10,
          fontWeight: FontWeight.bold,
          color: AppColors.border.withValues(alpha: 0.5),
        ),
      ),
    );
  }
}

/// Widget pour gerer les evenements qui se chevauchent dans une colonne.
///
/// Calcule les positions et largeurs pour afficher les evenements
/// cote a cote quand ils se chevauchent.
class OverlappingEventsLayout extends StatelessWidget {
  const OverlappingEventsLayout({
    super.key,
    required this.events,
    required this.dayStart,
    required this.hourHeight,
    required this.columnWidth,
    this.onEventTap,
    this.horizontalPadding = 2.0,
  });

  /// Liste des evenements pour cette colonne/jour
  final List<EventItem> events;

  /// Date de debut du jour (minuit)
  final DateTime dayStart;

  /// Hauteur d'une heure en pixels
  final double hourHeight;

  /// Largeur de la colonne
  final double columnWidth;

  /// Callback au tap sur un evenement
  final void Function(EventItem)? onEventTap;

  /// Padding horizontal entre les evenements
  final double horizontalPadding;

  @override
  Widget build(BuildContext context) {
    if (events.isEmpty) {
      return const SizedBox.shrink();
    }

    // Calculer les groupes d'evenements qui se chevauchent
    final groups = _calculateOverlapGroups(events);
    final List<Widget> positionedEvents = [];

    for (final group in groups) {
      final groupWidth = (columnWidth - horizontalPadding * 2) / group.length;

      for (int i = 0; i < group.length; i++) {
        final event = group[i];
        final top = _getTopOffset(event.startDateTime);
        final height = _getEventHeight(event);
        final left = horizontalPadding + (i * groupWidth);

        positionedEvents.add(
          Positioned(
            top: top,
            left: left,
            width: groupWidth - 1, // -1 pour l'espacement
            height: height,
            child: WeekEventTile(
              event: event,
              onTap: onEventTap != null ? () => onEventTap!(event) : null,
            ),
          ),
        );
      }
    }

    return Stack(children: positionedEvents);
  }

  /// Calcule l'offset vertical depuis le debut du jour
  double _getTopOffset(DateTime startTime) {
    final minutesSinceMidnight =
        startTime.hour * 60 + startTime.minute;
    return (minutesSinceMidnight / 60) * hourHeight;
  }

  /// Calcule la hauteur de l'evenement en pixels
  double _getEventHeight(EventItem event) {
    if (event.isAllDay) {
      // Pour les evenements toute la journee, hauteur fixe
      return hourHeight * 0.75;
    }

    final durationMinutes =
        event.endDateTime.difference(event.startDateTime).inMinutes;
    // Hauteur minimum de 20 pixels
    return (durationMinutes / 60 * hourHeight).clamp(20.0, 24 * hourHeight);
  }

  /// Groupe les evenements qui se chevauchent ensemble
  List<List<EventItem>> _calculateOverlapGroups(List<EventItem> events) {
    if (events.isEmpty) return [];

    // Trier par heure de debut
    final sortedEvents = List<EventItem>.from(events)
      ..sort((a, b) => a.startDateTime.compareTo(b.startDateTime));

    final List<List<EventItem>> groups = [];
    List<EventItem> currentGroup = [sortedEvents.first];
    DateTime currentGroupEnd = sortedEvents.first.endDateTime;

    for (int i = 1; i < sortedEvents.length; i++) {
      final event = sortedEvents[i];

      if (event.startDateTime.isBefore(currentGroupEnd)) {
        // L'evenement chevauche le groupe actuel
        currentGroup.add(event);
        if (event.endDateTime.isAfter(currentGroupEnd)) {
          currentGroupEnd = event.endDateTime;
        }
      } else {
        // Nouveau groupe
        groups.add(currentGroup);
        currentGroup = [event];
        currentGroupEnd = event.endDateTime;
      }
    }

    // Ajouter le dernier groupe
    groups.add(currentGroup);

    return groups;
  }
}
