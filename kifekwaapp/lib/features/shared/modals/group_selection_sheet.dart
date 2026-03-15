import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/neo_brutal_theme.dart';
import '../../../core/widgets/bottom_sheet.dart';
import '../../../core/widgets/neo_input.dart';

/// Modele simplifie d'un groupe pour l'affichage dans la selection.
class GroupItem {
  const GroupItem({
    required this.id,
    required this.name,
    this.memberCount = 0,
  });

  final String id;
  final String name;
  final int memberCount;

  /// Initiale pour l'avatar
  String get initial => name.isNotEmpty ? name[0].toUpperCase() : '?';
}

/// Affiche le bottom sheet de selection de groupes.
///
/// Permet a l'utilisateur de selectionner des groupes pour les associer
/// a un evenement.
///
/// [selectedGroupIds] contient les IDs des groupes deja selectionnes.
/// [onSelectionChanged] est appele quand la selection change.
///
/// Exemple d'utilisation :
/// ```dart
/// showGroupSelectionSheet(
///   context: context,
///   selectedGroupIds: _selectedGroups.map((g) => g.id).toSet(),
///   onSelectionChanged: (groups) {
///     setState(() => _selectedGroups = groups);
///   },
/// );
/// ```
Future<void> showGroupSelectionSheet({
  required BuildContext context,
  required Set<String> selectedGroupIds,
  required void Function(List<GroupItem> groups) onSelectionChanged,
}) {
  return showNeoScrollableBottomSheet(
    context: context,
    initialChildSize: 0.6,
    minChildSize: 0.4,
    maxChildSize: 0.9,
    builder: (context, scrollController) => GroupSelectionSheet(
      scrollController: scrollController,
      selectedGroupIds: selectedGroupIds,
      onSelectionChanged: onSelectionChanged,
    ),
  );
}

/// Widget du contenu du GroupSelectionSheet.
class GroupSelectionSheet extends StatefulWidget {
  const GroupSelectionSheet({
    super.key,
    required this.scrollController,
    required this.selectedGroupIds,
    required this.onSelectionChanged,
  });

  final ScrollController scrollController;
  final Set<String> selectedGroupIds;
  final void Function(List<GroupItem> groups) onSelectionChanged;

  @override
  State<GroupSelectionSheet> createState() => _GroupSelectionSheetState();
}

class _GroupSelectionSheetState extends State<GroupSelectionSheet> {
  final TextEditingController _searchController = TextEditingController();
  List<GroupItem> _filteredGroups = [];
  late Set<String> _selectedIds;
  bool _isLoading = false;

  // Donnees mock pour le developpement
  final List<GroupItem> _mockGroups = const [
    GroupItem(id: '1', name: 'Famille', memberCount: 5),
    GroupItem(id: '2', name: 'Travail', memberCount: 12),
    GroupItem(id: '3', name: 'Amis proches', memberCount: 8),
    GroupItem(id: '4', name: 'Sport', memberCount: 15),
    GroupItem(id: '5', name: 'Voyage Espagne', memberCount: 4),
    GroupItem(id: '6', name: 'Projet Alpha', memberCount: 6),
  ];

  @override
  void initState() {
    super.initState();
    _selectedIds = Set.from(widget.selectedGroupIds);
    _searchController.addListener(_onSearchChanged);
    _filterGroups('');
  }

  @override
  void dispose() {
    _searchController.removeListener(_onSearchChanged);
    _searchController.dispose();
    super.dispose();
  }

  void _onSearchChanged() {
    _filterGroups(_searchController.text);
  }

  void _filterGroups(String query) {
    setState(() {
      _isLoading = true;
    });

    Future.delayed(const Duration(milliseconds: 100), () {
      if (!mounted) return;

      final lowerQuery = query.toLowerCase();
      final filtered = _mockGroups.where((group) {
        if (query.isEmpty) return true;
        return group.name.toLowerCase().contains(lowerQuery);
      }).toList();

      setState(() {
        _filteredGroups = filtered;
        _isLoading = false;
      });
    });
  }

  void _toggleGroup(GroupItem group) {
    setState(() {
      if (_selectedIds.contains(group.id)) {
        _selectedIds.remove(group.id);
      } else {
        _selectedIds.add(group.id);
      }
    });

    // Notifier le parent avec la liste des groupes selectionnes
    final selectedGroups =
        _mockGroups.where((g) => _selectedIds.contains(g.id)).toList();
    widget.onSelectionChanged(selectedGroups);
  }

  @override
  Widget build(BuildContext context) {
    final textTheme = Theme.of(context).textTheme;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Titre
        Text(
          'Selectionner des groupes',
          style: textTheme.titleMedium?.copyWith(
            fontWeight: FontWeight.w600,
          ),
        ),
        const SizedBox(height: NeoBrutalTheme.paddingL),

        // Champ de recherche
        NeoInput(
          label: 'Rechercher',
          controller: _searchController,
          prefixIcon: Icons.search,
          hintText: 'Nom du groupe',
        ),
        const SizedBox(height: NeoBrutalTheme.paddingL),

        // Liste des groupes
        Expanded(
          child: _isLoading
              ? const Center(
                  child: CircularProgressIndicator(
                    color: AppColors.hotPink,
                  ),
                )
              : _filteredGroups.isEmpty
                  ? Center(
                      child: Text(
                        'Aucun groupe trouve',
                        style: textTheme.bodyMedium?.copyWith(
                          color: AppColors.border.withValues(alpha: 0.6),
                        ),
                      ),
                    )
                  : ListView.builder(
                      controller: widget.scrollController,
                      itemCount: _filteredGroups.length,
                      itemBuilder: (context, index) {
                        final group = _filteredGroups[index];
                        final isSelected = _selectedIds.contains(group.id);
                        return _GroupListTile(
                          group: group,
                          isSelected: isSelected,
                          onTap: () => _toggleGroup(group),
                        );
                      },
                    ),
        ),
      ],
    );
  }
}

/// Tuile de groupe dans la liste de selection.
class _GroupListTile extends StatelessWidget {
  const _GroupListTile({
    required this.group,
    required this.isSelected,
    required this.onTap,
  });

  final GroupItem group;
  final bool isSelected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final textTheme = Theme.of(context).textTheme;

    return InkWell(
      onTap: onTap,
      borderRadius: NeoBrutalTheme.radiusSmall,
      child: Container(
        padding: const EdgeInsets.symmetric(
          horizontal: NeoBrutalTheme.paddingS,
          vertical: NeoBrutalTheme.paddingM,
        ),
        decoration: isSelected
            ? BoxDecoration(
                color: AppColors.mint.withValues(alpha: 0.2),
                borderRadius: NeoBrutalTheme.radiusSmall,
              )
            : null,
        child: Row(
          children: [
            // Avatar du groupe
            Container(
              width: NeoBrutalTheme.avatarSizeMedium,
              height: NeoBrutalTheme.avatarSizeMedium,
              decoration: BoxDecoration(
                color: isSelected ? AppColors.mint : AppColors.skyBlue,
                shape: BoxShape.circle,
                border: Border.all(
                  color: AppColors.border,
                  width: NeoBrutalTheme.borderWidthThin,
                ),
              ),
              child: Center(
                child: Icon(
                  Icons.group,
                  size: 20,
                  color: AppColors.border,
                ),
              ),
            ),
            const SizedBox(width: NeoBrutalTheme.paddingM),

            // Nom et nombre de membres
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    group.name,
                    style: textTheme.bodyMedium?.copyWith(
                      fontWeight: FontWeight.w700,
                      color: AppColors.border,
                    ),
                  ),
                  Text(
                    '${group.memberCount} membre${group.memberCount > 1 ? 's' : ''}',
                    style: textTheme.bodySmall?.copyWith(
                      color: AppColors.border.withValues(alpha: 0.6),
                    ),
                  ),
                ],
              ),
            ),

            // Checkbox
            Container(
              width: 24,
              height: 24,
              decoration: BoxDecoration(
                color: isSelected ? AppColors.mint : AppColors.white,
                borderRadius: NeoBrutalTheme.radiusSmall,
                border: Border.all(
                  color: AppColors.border,
                  width: NeoBrutalTheme.borderWidthThin,
                ),
              ),
              child: isSelected
                  ? Icon(
                      Icons.check,
                      size: 18,
                      color: AppColors.border,
                    )
                  : null,
            ),
          ],
        ),
      ),
    );
  }
}
