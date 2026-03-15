import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/neo_brutal_theme.dart';
import '../../../core/widgets/bottom_sheet.dart';
import '../../../core/widgets/neo_card.dart';
import '../../../router/route_paths.dart';

/// Type de creation selectionnable dans le CreateChooserSheet.
enum CreateType {
  event,
  period,
}

/// Affiche le bottom sheet de choix de creation.
///
/// Permet a l'utilisateur de choisir entre creer un evenement ou une periode.
/// La selection navigue vers EventFormScreen avec le type pre-selectionne.
///
/// Exemple d'utilisation :
/// ```dart
/// FloatingActionButton(
///   onPressed: () => showCreateChooserSheet(context),
///   child: Icon(Icons.add),
/// )
/// ```
Future<void> showCreateChooserSheet(BuildContext context) {
  return showNeoBottomSheet(
    context: context,
    builder: (context) => const CreateChooserSheet(),
  );
}

/// Widget du contenu du CreateChooserSheet.
///
/// Affiche un titre et deux NeoCards cote a cote :
/// - Evenement (icone calendrier, couleur skyBlue)
/// - Periode (icone epingle, couleur peach)
class CreateChooserSheet extends StatelessWidget {
  const CreateChooserSheet({super.key});

  void _onEventSelected(BuildContext context) {
    Navigator.pop(context);
    context.push(RoutePaths.calendarNew(type: CreateType.event));
  }

  void _onPeriodSelected(BuildContext context) {
    Navigator.pop(context);
    context.push(RoutePaths.calendarNew(type: CreateType.period));
  }

  @override
  Widget build(BuildContext context) {
    final textTheme = Theme.of(context).textTheme;

    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Titre
        Text(
          'Que voulez-vous creer ?',
          style: textTheme.titleMedium?.copyWith(
            fontWeight: FontWeight.w600,
          ),
        ),
        const SizedBox(height: NeoBrutalTheme.paddingL),

        // Cards de selection
        Row(
          children: [
            // Card Evenement
            Expanded(
              child: _CreateOptionCard(
                icon: Icons.event,
                label: 'Evenement',
                color: AppColors.skyBlue,
                onTap: () => _onEventSelected(context),
              ),
            ),
            const SizedBox(width: NeoBrutalTheme.paddingM),

            // Card Periode
            Expanded(
              child: _CreateOptionCard(
                icon: Icons.push_pin,
                label: 'Periode',
                color: AppColors.peach,
                onTap: () => _onPeriodSelected(context),
              ),
            ),
          ],
        ),

        // Padding bottom pour safe area
        SizedBox(height: MediaQuery.of(context).padding.bottom),
      ],
    );
  }
}

/// Card d'option de creation avec icone, label et couleur.
class _CreateOptionCard extends StatelessWidget {
  const _CreateOptionCard({
    required this.icon,
    required this.label,
    required this.color,
    required this.onTap,
  });

  final IconData icon;
  final String label;
  final Color color;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final textTheme = Theme.of(context).textTheme;

    return NeoCard(
      color: color,
      onTap: onTap,
      padding: const EdgeInsets.symmetric(
        horizontal: NeoBrutalTheme.paddingL,
        vertical: NeoBrutalTheme.paddingXL,
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(
            icon,
            size: 32,
            color: AppColors.border,
          ),
          const SizedBox(height: NeoBrutalTheme.paddingS),
          Text(
            label,
            style: textTheme.titleSmall?.copyWith(
              fontWeight: FontWeight.w600,
              color: AppColors.border,
            ),
          ),
        ],
      ),
    );
  }
}
