import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../../../../core/theme/app_colors.dart';
import '../../../../core/theme/neo_brutal_theme.dart';
import '../../domain/calendar_item.dart';

/// Banniere semi-transparente pour afficher une periode.
///
/// Utilisable dans WeekView (en haut des colonnes) et MonthView (en bandeau).
/// Design: fond colore semi-transparent avec icone epingle et titre.
class PeriodBanner extends StatelessWidget {
  const PeriodBanner({
    super.key,
    required this.period,
    this.onTap,
    this.compact = false,
  });

  /// La periode a afficher
  final PeriodItem period;

  /// Callback au tap (navigation vers PeriodDetailScreen)
  final VoidCallback? onTap;

  /// Mode compact pour les petits espaces (ex: cellule mois)
  final bool compact;

  /// Hauteur de la banniere
  static const double bannerHeight = 20.0;

  /// Hauteur en mode compact
  static const double bannerHeightCompact = 16.0;

  @override
  Widget build(BuildContext context) {
    final height = compact ? bannerHeightCompact : bannerHeight;

    return GestureDetector(
      onTap: onTap,
      child: Container(
        height: height,
        decoration: BoxDecoration(
          color: period.color.withValues(alpha: 0.25),
          border: Border(
            bottom: BorderSide(
              color: period.color,
              width: compact ? 1.5 : 2.0,
            ),
          ),
        ),
        padding: EdgeInsets.symmetric(
          horizontal: compact ? NeoBrutalTheme.paddingXS : NeoBrutalTheme.paddingS,
        ),
        child: Row(
          children: [
            // Icone epingle
            Text(
              '\u{1F4CC}', // Emoji epingle
              style: TextStyle(
                fontSize: compact ? 8 : 10,
              ),
            ),
            const SizedBox(width: NeoBrutalTheme.paddingXS),
            // Titre de la periode
            Expanded(
              child: Text(
                period.title,
                style: GoogleFonts.spaceMono(
                  fontSize: compact ? 8 : 10,
                  fontWeight: FontWeight.w600,
                  color: AppColors.border,
                ),
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Widget pour afficher plusieurs bannieres de periodes empilees.
///
/// Utile quand plusieurs periodes se chevauchent sur un meme jour.
class PeriodBannerStack extends StatelessWidget {
  const PeriodBannerStack({
    super.key,
    required this.periods,
    this.onPeriodTap,
    this.compact = false,
    this.maxVisible = 2,
  });

  /// Liste des periodes a afficher
  final List<PeriodItem> periods;

  /// Callback au tap sur une periode
  final void Function(PeriodItem)? onPeriodTap;

  /// Mode compact
  final bool compact;

  /// Nombre maximum de bannieres visibles (le reste est indique par "+N")
  final int maxVisible;

  @override
  Widget build(BuildContext context) {
    if (periods.isEmpty) {
      return const SizedBox.shrink();
    }

    final visiblePeriods = periods.take(maxVisible).toList();
    final hiddenCount = periods.length - maxVisible;

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        // Bannieres visibles
        ...visiblePeriods.map(
          (period) => PeriodBanner(
            period: period,
            compact: compact,
            onTap: onPeriodTap != null ? () => onPeriodTap!(period) : null,
          ),
        ),
        // Indicateur "+N" si des periodes sont masquees
        if (hiddenCount > 0)
          Container(
            height: compact
                ? PeriodBanner.bannerHeightCompact
                : PeriodBanner.bannerHeight,
            padding: EdgeInsets.symmetric(
              horizontal:
                  compact ? NeoBrutalTheme.paddingXS : NeoBrutalTheme.paddingS,
            ),
            decoration: BoxDecoration(
              color: AppColors.border.withValues(alpha: 0.08),
            ),
            child: Center(
              child: Text(
                '+$hiddenCount',
                style: GoogleFonts.spaceMono(
                  fontSize: compact ? 8 : 10,
                  fontWeight: FontWeight.w700,
                  color: AppColors.border.withValues(alpha: 0.5),
                ),
              ),
            ),
          ),
      ],
    );
  }
}
