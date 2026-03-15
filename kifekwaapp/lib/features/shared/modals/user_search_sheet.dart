import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/neo_brutal_theme.dart';
import '../../../core/widgets/bottom_sheet.dart';
import '../../../core/widgets/neo_input.dart';

/// Modele simplifie d'un utilisateur pour l'affichage dans la recherche.
class UserSearchResult {
  const UserSearchResult({
    required this.id,
    required this.username,
    required this.displayName,
  });

  final String id;
  final String username;
  final String displayName;

  /// Initiale pour l'avatar
  String get initial => displayName.isNotEmpty ? displayName[0].toUpperCase() : '?';
}

/// Affiche le bottom sheet de recherche d'utilisateurs.
///
/// Permet a l'utilisateur de rechercher et selectionner des utilisateurs
/// pour les inviter a un evenement.
///
/// [onUserSelected] est appele quand un utilisateur est selectionne.
/// Le sheet reste ouvert pour permettre des selections multiples.
///
/// Exemple d'utilisation :
/// ```dart
/// showUserSearchSheet(
///   context: context,
///   onUserSelected: (user) {
///     setState(() => _invitedUsers.add(user));
///   },
///   excludedUserIds: _invitedUsers.map((u) => u.id).toSet(),
/// );
/// ```
Future<void> showUserSearchSheet({
  required BuildContext context,
  required void Function(UserSearchResult user) onUserSelected,
  Set<String> excludedUserIds = const {},
}) {
  return showNeoScrollableBottomSheet(
    context: context,
    initialChildSize: 0.6,
    minChildSize: 0.4,
    maxChildSize: 0.9,
    builder: (context, scrollController) => UserSearchSheet(
      scrollController: scrollController,
      onUserSelected: onUserSelected,
      excludedUserIds: excludedUserIds,
    ),
  );
}

/// Widget du contenu du UserSearchSheet.
class UserSearchSheet extends StatefulWidget {
  const UserSearchSheet({
    super.key,
    required this.scrollController,
    required this.onUserSelected,
    this.excludedUserIds = const {},
  });

  final ScrollController scrollController;
  final void Function(UserSearchResult user) onUserSelected;
  final Set<String> excludedUserIds;

  @override
  State<UserSearchSheet> createState() => _UserSearchSheetState();
}

class _UserSearchSheetState extends State<UserSearchSheet> {
  final TextEditingController _searchController = TextEditingController();
  List<UserSearchResult> _searchResults = [];
  bool _isLoading = false;

  // Donnees mock pour le developpement
  final List<UserSearchResult> _mockUsers = const [
    UserSearchResult(id: '1', username: 'alice', displayName: 'Alice Martin'),
    UserSearchResult(id: '2', username: 'bob', displayName: 'Bob Dupont'),
    UserSearchResult(id: '3', username: 'charlie', displayName: 'Charlie Durand'),
    UserSearchResult(id: '4', username: 'diana', displayName: 'Diana Leroy'),
    UserSearchResult(id: '5', username: 'eve', displayName: 'Eve Bernard'),
    UserSearchResult(id: '6', username: 'frank', displayName: 'Frank Petit'),
    UserSearchResult(id: '7', username: 'grace', displayName: 'Grace Moreau'),
    UserSearchResult(id: '8', username: 'henry', displayName: 'Henry Garcia'),
  ];

  @override
  void initState() {
    super.initState();
    _searchController.addListener(_onSearchChanged);
    // Afficher tous les utilisateurs au debut
    _filterUsers('');
  }

  @override
  void dispose() {
    _searchController.removeListener(_onSearchChanged);
    _searchController.dispose();
    super.dispose();
  }

  void _onSearchChanged() {
    _filterUsers(_searchController.text);
  }

  void _filterUsers(String query) {
    setState(() {
      _isLoading = true;
    });

    // Simuler un delai de recherche
    Future.delayed(const Duration(milliseconds: 100), () {
      if (!mounted) return;

      final lowerQuery = query.toLowerCase();
      final filtered = _mockUsers.where((user) {
        // Exclure les utilisateurs deja invites
        if (widget.excludedUserIds.contains(user.id)) return false;
        // Filtrer par nom ou username
        if (query.isEmpty) return true;
        return user.displayName.toLowerCase().contains(lowerQuery) ||
            user.username.toLowerCase().contains(lowerQuery);
      }).toList();

      setState(() {
        _searchResults = filtered;
        _isLoading = false;
      });
    });
  }

  void _onUserTap(UserSearchResult user) {
    widget.onUserSelected(user);
    // Mettre a jour la liste pour exclure l'utilisateur selectionne
    _filterUsers(_searchController.text);
  }

  @override
  Widget build(BuildContext context) {
    final textTheme = Theme.of(context).textTheme;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Titre
        Text(
          'Inviter des participants',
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
          hintText: 'Nom ou @username',
        ),
        const SizedBox(height: NeoBrutalTheme.paddingL),

        // Liste des resultats
        Expanded(
          child: _isLoading
              ? const Center(
                  child: CircularProgressIndicator(
                    color: AppColors.hotPink,
                  ),
                )
              : _searchResults.isEmpty
                  ? Center(
                      child: Text(
                        'Aucun utilisateur trouve',
                        style: textTheme.bodyMedium?.copyWith(
                          color: AppColors.border.withValues(alpha: 0.6),
                        ),
                      ),
                    )
                  : ListView.builder(
                      controller: widget.scrollController,
                      itemCount: _searchResults.length,
                      itemBuilder: (context, index) {
                        final user = _searchResults[index];
                        return _UserListTile(
                          user: user,
                          onTap: () => _onUserTap(user),
                        );
                      },
                    ),
        ),
      ],
    );
  }
}

/// Tuile d'utilisateur dans la liste de recherche.
class _UserListTile extends StatelessWidget {
  const _UserListTile({
    required this.user,
    required this.onTap,
  });

  final UserSearchResult user;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final textTheme = Theme.of(context).textTheme;

    return InkWell(
      onTap: onTap,
      borderRadius: NeoBrutalTheme.radiusSmall,
      child: Padding(
        padding: const EdgeInsets.symmetric(
          horizontal: NeoBrutalTheme.paddingS,
          vertical: NeoBrutalTheme.paddingM,
        ),
        child: Row(
          children: [
            // Avatar
            Container(
              width: NeoBrutalTheme.avatarSizeMedium,
              height: NeoBrutalTheme.avatarSizeMedium,
              decoration: BoxDecoration(
                color: AppColors.lavender,
                shape: BoxShape.circle,
                border: Border.all(
                  color: AppColors.border,
                  width: NeoBrutalTheme.borderWidthThin,
                ),
              ),
              child: Center(
                child: Text(
                  user.initial,
                  style: textTheme.titleSmall?.copyWith(
                    fontWeight: FontWeight.w700,
                    color: AppColors.border,
                  ),
                ),
              ),
            ),
            const SizedBox(width: NeoBrutalTheme.paddingM),

            // Nom et username
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    user.displayName,
                    style: textTheme.bodyMedium?.copyWith(
                      fontWeight: FontWeight.w700,
                      color: AppColors.border,
                    ),
                  ),
                  Text(
                    '@${user.username}',
                    style: textTheme.bodySmall?.copyWith(
                      color: AppColors.border.withValues(alpha: 0.6),
                    ),
                  ),
                ],
              ),
            ),

            // Icone d'ajout
            Icon(
              Icons.add_circle_outline,
              color: AppColors.mint,
              size: 24,
            ),
          ],
        ),
      ),
    );
  }
}
