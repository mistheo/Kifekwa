import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/neo_brutal_theme.dart';
import '../../../core/widgets/bottom_sheet.dart';

/// Liste des 10 couleurs pastel disponibles pour la selection.
const List<Color> _paletteColors = [
  AppColors.lavender,
  AppColors.pink,
  AppColors.hotPink,
  AppColors.skyBlue,
  AppColors.mint,
  AppColors.sage,
  AppColors.peach,
  AppColors.lemon,
  AppColors.coral,
  AppColors.lilac,
];

/// Affiche le bottom sheet pour selectionner une couleur.
///
/// Affiche une grille 5x2 des 10 couleurs pastel de la palette Kifekwa.
/// La couleur actuellement selectionnee est mise en evidence avec une
/// bordure plus epaisse et une ombre decalee.
///
/// [selectedColor] est la couleur actuellement selectionnee.
/// [onColorSelected] est appele quand l'utilisateur selectionne une couleur.
Future<void> showColorPickerSheet({
  required BuildContext context,
  required Color selectedColor,
  required void Function(Color color) onColorSelected,
}) {
  return showNeoBottomSheet(
    context: context,
    builder: (context) => ColorPickerSheet(
      selectedColor: selectedColor,
      onColorSelected: onColorSelected,
    ),
  );
}

/// Widget du contenu du ColorPickerSheet.
class ColorPickerSheet extends StatelessWidget {
  const ColorPickerSheet({
    super.key,
    required this.selectedColor,
    required this.onColorSelected,
  });

  final Color selectedColor;
  final void Function(Color color) onColorSelected;

  @override
  Widget build(BuildContext context) {
    final textTheme = Theme.of(context).textTheme;

    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Titre
        Text(
          'Choisir une couleur',
          style: textTheme.titleMedium?.copyWith(
            fontWeight: FontWeight.w600,
          ),
        ),
        const SizedBox(height: NeoBrutalTheme.paddingXL),

        // Grille 5x2 des couleurs
        GridView.builder(
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
            crossAxisCount: 5,
            crossAxisSpacing: NeoBrutalTheme.paddingM,
            mainAxisSpacing: NeoBrutalTheme.paddingM,
            childAspectRatio: 1,
          ),
          itemCount: _paletteColors.length,
          itemBuilder: (context, index) {
            final color = _paletteColors[index];
            final isSelected = color == selectedColor;

            return _ColorTile(
              color: color,
              isSelected: isSelected,
              onTap: () {
                onColorSelected(color);
                Navigator.pop(context);
              },
            );
          },
        ),

        // Padding bottom pour safe area
        SizedBox(height: MediaQuery.of(context).padding.bottom),
      ],
    );
  }
}

/// Tuile de couleur individuelle dans la grille.
class _ColorTile extends StatelessWidget {
  const _ColorTile({
    required this.color,
    required this.isSelected,
    required this.onTap,
  });

  final Color color;
  final bool isSelected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: AnimatedContainer(
        duration: NeoBrutalTheme.animationDurationFast,
        curve: NeoBrutalTheme.animationCurve,
        decoration: BoxDecoration(
          color: color,
          borderRadius: NeoBrutalTheme.radiusSmall,
          border: Border.all(
            color: AppColors.border,
            width: isSelected
                ? NeoBrutalTheme.borderWidthThick
                : NeoBrutalTheme.borderWidthThin,
          ),
          boxShadow: isSelected
              ? [
                  BoxShadow(
                    color: AppColors.shadow,
                    offset: NeoBrutalTheme.shadowOffsetSmall,
                    blurRadius: 0,
                    spreadRadius: 0,
                  ),
                ]
              : [],
        ),
        child: isSelected
            ? Center(
                child: Icon(
                  Icons.check,
                  color: AppColors.border,
                  size: 24,
                ),
              )
            : null,
      ),
    );
  }
}
