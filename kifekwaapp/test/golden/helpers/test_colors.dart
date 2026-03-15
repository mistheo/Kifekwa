import 'package:flutter/material.dart';
import 'package:kifekwaapp/core/theme/app_colors.dart';

/// Configuration des couleurs de test pour les golden tests.
///
/// Fournit un accès aux 10 couleurs pastel du design system
/// avec des utilitaires pour itérer sur toutes les couleurs.
class TestColors {
  TestColors._();

  /// Map des 10 couleurs pastel avec leurs identifiants string
  static const Map<String, Color> all = {
    'lavender': AppColors.lavender,
    'pink': AppColors.pink,
    'hotPink': AppColors.hotPink,
    'skyBlue': AppColors.skyBlue,
    'mint': AppColors.mint,
    'sage': AppColors.sage,
    'peach': AppColors.peach,
    'lemon': AppColors.lemon,
    'coral': AppColors.coral,
    'lilac': AppColors.lilac,
  };

  /// Liste des entrées couleur pour itération ordonnée
  static List<MapEntry<String, Color>> get entries => all.entries.toList();

  /// Itère sur toutes les couleurs et exécute une fonction de test
  static void forEachColor(
    void Function(String colorName, Color color) testFn,
  ) {
    for (final entry in all.entries) {
      testFn(entry.key, entry.value);
    }
  }

  /// Génère un groupe de tests pour chaque couleur
  static void generateColorTests({
    required String groupName,
    required void Function(String colorName, Color color) testGenerator,
  }) {
    for (final entry in all.entries) {
      testGenerator(entry.key, entry.value);
    }
  }
}
