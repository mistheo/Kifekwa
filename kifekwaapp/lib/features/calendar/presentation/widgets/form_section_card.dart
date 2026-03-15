import 'package:flutter/material.dart';

import '../../../../core/theme/app_colors.dart';
import '../../../../core/theme/neo_brutal_theme.dart';
import '../../../../core/widgets/neo_card.dart';

/// Widget FormSectionCard - Section de formulaire neo-brutaliste.
///
/// Combine un titre de section avec un NeoCard contenant le contenu.
/// Utilise pour structurer les formulaires Event/Period.
///
/// Exemple d'utilisation :
/// ```dart
/// FormSectionCard(
///   title: 'Informations',
///   child: Column(
///     children: [
///       NeoInput(label: 'Titre'),
///       NeoInput(label: 'Description'),
///     ],
///   ),
/// )
/// ```
class FormSectionCard extends StatelessWidget {
  const FormSectionCard({
    super.key,
    required this.title,
    required this.child,
    this.color,
  });

  /// Titre de la section (affiche au-dessus du card)
  final String title;

  /// Contenu de la section
  final Widget child;

  /// Couleur de fond du card (defaut: blanc)
  final Color? color;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Titre de section
        Padding(
          padding: const EdgeInsets.only(
            left: NeoBrutalTheme.paddingXS,
            bottom: NeoBrutalTheme.paddingS,
          ),
          child: Text(
            title,
            style: const TextStyle(
              fontFamily: 'Space Mono',
              fontSize: 13,
              fontWeight: FontWeight.bold,
              color: AppColors.border,
            ),
          ),
        ),
        // Card avec contenu
        NeoCard(
          color: color ?? AppColors.white,
          child: child,
        ),
      ],
    );
  }
}
