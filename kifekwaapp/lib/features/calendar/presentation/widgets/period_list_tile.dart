import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:intl/intl.dart';

import '../../../../core/theme/app_colors.dart';
import '../../../../core/theme/neo_brutal_theme.dart';
import '../../../../core/widgets/neo_card.dart';
import '../../domain/calendar_item.dart';

/// Widget affichant une periode dans la vue liste.
///
/// Design:
/// - Fond teinte avec la couleur de la periode (opacity 0.3)
/// - Icone epingle a gauche
/// - Titre + plage de dates (du X au Y)
/// - Style NeoCard avec fond colore
class PeriodListTile extends StatelessWidget {
  const PeriodListTile({
    super.key,
    required this.period,
    this.onTap,
  });

  /// Periode a afficher
  final PeriodItem period;

  /// Callback au tap (navigation vers PeriodDetailScreen)
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return NeoCard(
      style: NeoCardStyle.flat,
      color: period.color.withValues(alpha: 0.3),
      onTap: onTap,
      padding: const EdgeInsets.symmetric(
        horizontal: NeoBrutalTheme.paddingM,
        vertical: NeoBrutalTheme.paddingS,
      ),
      child: Row(
        children: [
          // Icone epingle
          _buildPinIcon(),
          const SizedBox(width: NeoBrutalTheme.paddingM),
          // Contenu principal
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // Titre
                _buildTitle(),
                const SizedBox(height: 2),
                // Plage de dates
                _buildDateRange(),
              ],
            ),
          ),
        ],
      ),
    );
  }

  /// Icone epingle representant une periode
  Widget _buildPinIcon() {
    return Container(
      width: 24,
      height: 24,
      decoration: BoxDecoration(
        color: period.color,
        borderRadius: BorderRadius.circular(NeoBrutalTheme.borderRadiusSmall),
        border: Border.all(
          color: AppColors.border,
          width: 1.5,
        ),
      ),
      child: const Center(
        child: Text(
          '\u{1F4CC}', // Emoji epingle (📌)
          style: TextStyle(fontSize: 12),
        ),
      ),
    );
  }

  /// Titre de la periode
  Widget _buildTitle() {
    return Text(
      period.title,
      style: GoogleFonts.spaceMono(
        fontSize: 14,
        fontWeight: FontWeight.w600,
        color: AppColors.border,
      ),
      maxLines: 1,
      overflow: TextOverflow.ellipsis,
    );
  }

  /// Plage de dates de la periode
  Widget _buildDateRange() {
    final dateFormat = DateFormat('d MMM', 'fr_FR');
    final startStr = dateFormat.format(period.startDate);
    final endStr = dateFormat.format(period.endDate);

    return Text(
      'Du $startStr au $endStr',
      style: GoogleFonts.spaceMono(
        fontSize: 11,
        fontWeight: FontWeight.w500,
        color: AppColors.border.withValues(alpha: 0.6),
      ),
    );
  }
}
