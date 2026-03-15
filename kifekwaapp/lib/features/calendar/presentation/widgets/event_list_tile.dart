import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:intl/intl.dart';

import '../../../../core/theme/app_colors.dart';
import '../../../../core/theme/neo_brutal_theme.dart';
import '../../../../core/widgets/neo_card.dart';
import '../../domain/calendar_item.dart';

/// Widget affichant un evenement dans la vue liste.
///
/// Design:
/// - Point colore (8px) a gauche avec la couleur de l'event
/// - Date (jour + heure) en Space Mono
/// - Titre en semi-bold
/// - Icone ↻ si recurrent (a droite)
/// - Fond blanc, style NeoCard flat/cliquable
class EventListTile extends StatelessWidget {
  const EventListTile({
    super.key,
    required this.event,
    this.onTap,
  });

  /// Evenement a afficher
  final EventItem event;

  /// Callback au tap (navigation vers EventDetailScreen)
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return NeoCard(
      style: NeoCardStyle.flat,
      onTap: onTap,
      padding: const EdgeInsets.symmetric(
        horizontal: NeoBrutalTheme.paddingM,
        vertical: NeoBrutalTheme.paddingS,
      ),
      child: Row(
        children: [
          // Point colore
          _buildColorDot(),
          const SizedBox(width: NeoBrutalTheme.paddingM),
          // Contenu principal
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // Heure
                _buildTimeText(),
                const SizedBox(height: 2),
                // Titre
                _buildTitle(),
              ],
            ),
          ),
          // Icone recurrence
          if (event.isRecurring) _buildRecurrenceIcon(),
        ],
      ),
    );
  }

  /// Point colore representant la couleur de l'evenement
  Widget _buildColorDot() {
    return Container(
      width: 10,
      height: 10,
      decoration: BoxDecoration(
        color: event.color,
        shape: BoxShape.circle,
        border: Border.all(
          color: AppColors.border,
          width: 1.5,
        ),
      ),
    );
  }

  /// Texte de l'heure de l'evenement
  Widget _buildTimeText() {
    String timeText;

    if (event.isAllDay) {
      timeText = 'Toute la journee';
    } else {
      final startFormat = DateFormat('HH:mm', 'fr_FR');
      final endFormat = DateFormat('HH:mm', 'fr_FR');
      timeText =
          '${startFormat.format(event.startDateTime)} - ${endFormat.format(event.endDateTime)}';
    }

    return Text(
      timeText,
      style: GoogleFonts.spaceMono(
        fontSize: 11,
        fontWeight: FontWeight.w500,
        color: AppColors.border.withValues(alpha: 0.6),
      ),
    );
  }

  /// Titre de l'evenement
  Widget _buildTitle() {
    return Text(
      event.title,
      style: GoogleFonts.spaceMono(
        fontSize: 14,
        fontWeight: FontWeight.w600,
        color: AppColors.border,
      ),
      maxLines: 1,
      overflow: TextOverflow.ellipsis,
    );
  }

  /// Icone de recurrence
  Widget _buildRecurrenceIcon() {
    return Padding(
      padding: const EdgeInsets.only(left: NeoBrutalTheme.paddingS),
      child: Text(
        '\u21BB', // Symbole de recurrence (↻)
        style: GoogleFonts.spaceMono(
          fontSize: 16,
          fontWeight: FontWeight.bold,
          color: AppColors.border.withValues(alpha: 0.5),
        ),
      ),
    );
  }
}
