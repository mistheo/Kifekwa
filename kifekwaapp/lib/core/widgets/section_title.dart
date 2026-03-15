import 'package:flutter/material.dart';

import '../theme/app_colors.dart';
import '../theme/neo_brutal_theme.dart';

/// Widget SectionTitle - Titre de section néo-brutaliste.
///
/// Utilisé pour labeler les sections dans les formulaires et écrans.
/// Caractéristiques :
/// - Police Space Mono 14px bold
/// - Couleur noire (AppColors.border)
/// - Padding vertical par défaut de 8px
///
/// Exemple d'utilisation :
/// ```dart
/// SectionTitle(title: 'Date et heure')
///
/// SectionTitle(
///   title: 'Membres',
///   padding: EdgeInsets.only(top: 16, bottom: 8),
/// )
/// ```
class SectionTitle extends StatelessWidget {
  const SectionTitle({
    super.key,
    required this.title,
    this.padding,
  });

  /// Le texte du titre de section
  final String title;

  /// Padding personnalisé (défaut: vertical 8px)
  final EdgeInsetsGeometry? padding;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: padding ?? const EdgeInsets.symmetric(vertical: NeoBrutalTheme.paddingS),
      child: Text(
        title,
        style: const TextStyle(
          fontFamily: 'Space Mono',
          fontSize: 14,
          fontWeight: FontWeight.bold,
          color: AppColors.border,
        ),
      ),
    );
  }
}
