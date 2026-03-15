import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/neo_brutal_theme.dart';
import '../../../core/widgets/back_header.dart';
import '../../../core/widgets/neo_button.dart';
import '../../../core/widgets/neo_card.dart';
import '../data/event_providers.dart';
import '../data/models/event_response.dart';
import '../data/models/notif_rule.dart';
import 'widgets/form_section_card.dart';

/// EventDetailScreen - Affiche le detail complet d'un evenement.
///
/// Caracteristiques (CDC 8.3.2):
/// - BackHeader "Evenement" avec bouton edition en lemon
/// - Carte principale dans la couleur de l'evenement
/// - Section description (conditionnelle)
/// - Section rappels configures
/// - Boutons Repondre (skyBlue) + Supprimer (error)
class EventDetailScreen extends ConsumerWidget {
  const EventDetailScreen({
    super.key,
    required this.eventId,
  });

  /// ID de l'evenement a afficher
  final String eventId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final eventAsync = ref.watch(eventDetailProvider(eventId));

    return Scaffold(
      backgroundColor: AppColors.cream,
      body: SafeArea(
        child: eventAsync.when(
          loading: () => _buildLoading(),
          error: (error, stack) => _buildError(context, error),
          data: (event) => _buildContent(context, ref, event),
        ),
      ),
    );
  }

  /// Ecran de chargement
  Widget _buildLoading() {
    return Column(
      children: [
        const BackHeader(title: 'Evenement'),
        const Expanded(
          child: Center(
            child: CircularProgressIndicator(
              color: AppColors.hotPink,
            ),
          ),
        ),
      ],
    );
  }

  /// Ecran d'erreur
  Widget _buildError(BuildContext context, Object error) {
    return Column(
      children: [
        const BackHeader(title: 'Evenement'),
        Expanded(
          child: Padding(
            padding: const EdgeInsets.all(NeoBrutalTheme.paddingL),
            child: NeoCard(
              color: AppColors.error,
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Icon(
                    Icons.error_outline,
                    size: 48,
                    color: AppColors.border,
                  ),
                  const SizedBox(height: NeoBrutalTheme.paddingM),
                  Text(
                    'Erreur de chargement',
                    style: TextStyle(
                      fontFamily: 'Syne',
                      fontSize: 18,
                      fontWeight: FontWeight.w700,
                      color: AppColors.border,
                    ),
                  ),
                  const SizedBox(height: NeoBrutalTheme.paddingS),
                  Text(
                    error.toString(),
                    style: TextStyle(
                      fontFamily: 'Space Mono',
                      fontSize: 12,
                      color: AppColors.border.withValues(alpha: 0.7),
                    ),
                    textAlign: TextAlign.center,
                  ),
                ],
              ),
            ),
          ),
        ),
      ],
    );
  }

  /// Contenu principal
  Widget _buildContent(BuildContext context, WidgetRef ref, EventResponse event) {
    return Column(
      children: [
        // Header avec bouton edition
        BackHeader(
          title: 'Evenement',
          action: NeoButton(
            label: '✏️',
            size: NeoButtonSize.small,
            color: AppColors.lemon,
            onPressed: () => context.push('/calendar/event/$eventId/edit'),
          ),
        ),

        // Contenu scrollable
        Expanded(
          child: SingleChildScrollView(
            padding: const EdgeInsets.symmetric(
              horizontal: NeoBrutalTheme.paddingL,
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const SizedBox(height: NeoBrutalTheme.paddingS),

                // Carte principale
                _EventMainCard(event: event),
                const SizedBox(height: NeoBrutalTheme.paddingL),

                // Section description (conditionnelle)
                if (event.description.isNotEmpty) ...[
                  _DescriptionSection(description: event.description),
                  const SizedBox(height: NeoBrutalTheme.paddingL),
                ],

                // Section rappels (conditionnelle)
                if (event.notificationRules.isNotEmpty) ...[
                  _RemindersSection(rules: event.notificationRules),
                  const SizedBox(height: NeoBrutalTheme.paddingL),
                ],

                // Boutons d'action
                _ActionButtons(
                  eventId: eventId,
                  onDelete: () => _handleDelete(context, ref),
                  onRespond: () => _handleRespond(context),
                ),

                const SizedBox(height: NeoBrutalTheme.paddingXL),
              ],
            ),
          ),
        ),
      ],
    );
  }

  /// Gere la suppression de l'evenement
  Future<void> _handleDelete(BuildContext context, WidgetRef ref) async {
    // Confirmation de suppression
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => _DeleteConfirmDialog(),
    );

    if (confirmed == true && context.mounted) {
      try {
        final repository = ref.read(eventRepositoryProvider);
        await repository.deleteEvent(eventId);

        // Invalider le cache des evenements
        ref.invalidate(eventsProvider);

        // Retour a l'ecran precedent
        if (context.mounted) context.pop();
      } catch (e) {
        if (context.mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text('Erreur lors de la suppression: $e'),
              backgroundColor: AppColors.error,
            ),
          );
        }
      }
    }
  }

  /// Gere la reponse a l'invitation
  void _handleRespond(BuildContext context) {
    // TODO: Implementer EventResponseDialog (FRONT-036)
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: const Text('Fonctionnalite a venir (FRONT-036)'),
        backgroundColor: AppColors.skyBlue,
      ),
    );
  }
}

/// Carte principale affichant les informations de l'evenement
class _EventMainCard extends StatelessWidget {
  const _EventMainCard({required this.event});

  final EventResponse event;

  /// Convertit une couleur hex en Color Flutter
  Color get _eventColor {
    try {
      final colorValue = int.parse(event.color.substring(1), radix: 16) + 0xFF000000;
      return Color(colorValue);
    } catch (_) {
      return AppColors.skyBlue;
    }
  }

  /// Formate la date en francais
  String get _formattedDate {
    return DateFormat('EEEE d MMMM yyyy', 'fr_FR').format(event.startDatetime.toLocal());
  }

  /// Formate l'heure
  String _formatTime(DateTime dt) {
    return DateFormat('HH:mm', 'fr_FR').format(dt.toLocal());
  }

  /// Label du statut
  String? get _statusLabel {
    return switch (event.status) {
      EventStatus.tentative => 'Provisoire',
      EventStatus.cancelled => 'Annule',
      EventStatus.confirmed => null,
    };
  }

  /// Couleur du badge statut
  Color? get _statusColor {
    return switch (event.status) {
      EventStatus.tentative => AppColors.warning,
      EventStatus.cancelled => AppColors.error,
      EventStatus.confirmed => null,
    };
  }

  @override
  Widget build(BuildContext context) {
    return NeoCard(
      color: _eventColor,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Titre + badges
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: Text(
                  event.title,
                  style: TextStyle(
                    fontFamily: 'Syne',
                    fontSize: 24,
                    fontWeight: FontWeight.w800,
                    color: AppColors.border,
                  ),
                ),
              ),
              // Badge recurrent
              if (event.recurrence != null) ...[
                const SizedBox(width: NeoBrutalTheme.paddingS),
                _Badge(
                  label: '↻ Recurrent',
                  color: AppColors.mint,
                ),
              ],
            ],
          ),

          // Badge statut
          if (_statusLabel != null) ...[
            const SizedBox(height: NeoBrutalTheme.paddingS),
            _Badge(
              label: _statusLabel!,
              color: _statusColor!,
            ),
          ],

          const SizedBox(height: NeoBrutalTheme.paddingL),

          // Date
          Row(
            children: [
              Icon(
                Icons.calendar_today,
                size: 18,
                color: AppColors.border.withValues(alpha: 0.8),
              ),
              const SizedBox(width: NeoBrutalTheme.paddingS),
              Text(
                _formattedDate,
                style: TextStyle(
                  fontFamily: 'Space Mono',
                  fontSize: 14,
                  fontWeight: FontWeight.w600,
                  color: AppColors.border,
                ),
              ),
            ],
          ),

          // Heure (masquee si all_day)
          if (!event.allDay) ...[
            const SizedBox(height: NeoBrutalTheme.paddingS),
            Row(
              children: [
                Icon(
                  Icons.access_time,
                  size: 18,
                  color: AppColors.border.withValues(alpha: 0.8),
                ),
                const SizedBox(width: NeoBrutalTheme.paddingS),
                Text(
                  '${_formatTime(event.startDatetime)} → ${_formatTime(event.endDatetime)}',
                  style: TextStyle(
                    fontFamily: 'Space Mono',
                    fontSize: 14,
                    fontWeight: FontWeight.w600,
                    color: AppColors.border,
                  ),
                ),
              ],
            ),
          ],

          // Toute la journee indicator
          if (event.allDay) ...[
            const SizedBox(height: NeoBrutalTheme.paddingS),
            Row(
              children: [
                Icon(
                  Icons.wb_sunny_outlined,
                  size: 18,
                  color: AppColors.border.withValues(alpha: 0.8),
                ),
                const SizedBox(width: NeoBrutalTheme.paddingS),
                Text(
                  'Toute la journee',
                  style: TextStyle(
                    fontFamily: 'Space Mono',
                    fontSize: 14,
                    fontWeight: FontWeight.w600,
                    color: AppColors.border,
                  ),
                ),
              ],
            ),
          ],

          // Lieu (masque si vide)
          if (event.location.isNotEmpty) ...[
            const SizedBox(height: NeoBrutalTheme.paddingS),
            Row(
              children: [
                Icon(
                  Icons.location_on_outlined,
                  size: 18,
                  color: AppColors.border.withValues(alpha: 0.8),
                ),
                const SizedBox(width: NeoBrutalTheme.paddingS),
                Expanded(
                  child: Text(
                    event.location,
                    style: TextStyle(
                      fontFamily: 'Space Mono',
                      fontSize: 14,
                      color: AppColors.border.withValues(alpha: 0.8),
                    ),
                  ),
                ),
              ],
            ),
          ],
        ],
      ),
    );
  }
}

/// Badge stylise
class _Badge extends StatelessWidget {
  const _Badge({
    required this.label,
    required this.color,
  });

  final String label;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: NeoBrutalTheme.paddingS,
        vertical: NeoBrutalTheme.paddingXS,
      ),
      decoration: BoxDecoration(
        color: color,
        borderRadius: NeoBrutalTheme.radiusSmall,
        border: Border.all(
          color: AppColors.border,
          width: NeoBrutalTheme.borderWidthThin,
        ),
      ),
      child: Text(
        label,
        style: TextStyle(
          fontFamily: 'Space Mono',
          fontSize: 11,
          fontWeight: FontWeight.w700,
          color: AppColors.border,
        ),
      ),
    );
  }
}

/// Section description
class _DescriptionSection extends StatelessWidget {
  const _DescriptionSection({required this.description});

  final String description;

  @override
  Widget build(BuildContext context) {
    return FormSectionCard(
      title: 'Description',
      child: Text(
        description,
        style: TextStyle(
          fontFamily: 'Space Mono',
          fontSize: 14,
          color: AppColors.border.withValues(alpha: 0.9),
          height: 1.5,
        ),
      ),
    );
  }
}

/// Section rappels configures
class _RemindersSection extends StatelessWidget {
  const _RemindersSection({required this.rules});

  final List<NotifRule> rules;

  @override
  Widget build(BuildContext context) {
    return FormSectionCard(
      title: 'Rappels',
      child: Column(
        children: rules.map((rule) {
          return Padding(
            padding: const EdgeInsets.only(bottom: NeoBrutalTheme.paddingS),
            child: _ReminderTile(rule: rule),
          );
        }).toList(),
      ),
    );
  }
}

/// Tuile affichant une regle de notification (lecture seule)
class _ReminderTile extends StatelessWidget {
  const _ReminderTile({required this.rule});

  final NotifRule rule;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: NeoBrutalTheme.paddingM,
        vertical: NeoBrutalTheme.paddingS,
      ),
      decoration: BoxDecoration(
        color: AppColors.peach.withValues(alpha: 0.3),
        borderRadius: NeoBrutalTheme.radiusSmall,
        border: Border.all(
          color: AppColors.border,
          width: NeoBrutalTheme.borderWidthThin,
        ),
      ),
      child: Row(
        children: [
          Icon(
            Icons.notifications_outlined,
            size: 16,
            color: AppColors.border,
          ),
          const SizedBox(width: NeoBrutalTheme.paddingS),
          Text(
            rule.offsetLabel,
            style: TextStyle(
              fontFamily: 'Space Mono',
              fontSize: 13,
              fontWeight: FontWeight.w700,
              color: AppColors.border,
            ),
          ),
          const SizedBox(width: NeoBrutalTheme.paddingS),
          Text(
            'avant',
            style: TextStyle(
              fontFamily: 'Space Mono',
              fontSize: 12,
              color: AppColors.border.withValues(alpha: 0.7),
            ),
          ),
        ],
      ),
    );
  }
}

/// Boutons d'action (Repondre + Supprimer)
class _ActionButtons extends StatelessWidget {
  const _ActionButtons({
    required this.eventId,
    required this.onDelete,
    required this.onRespond,
  });

  final String eventId;
  final VoidCallback onDelete;
  final VoidCallback onRespond;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        // Bouton Repondre
        NeoButton(
          label: 'Repondre',
          color: AppColors.skyBlue,
          fullWidth: true,
          onPressed: onRespond,
        ),
        const SizedBox(height: NeoBrutalTheme.paddingM),

        // Bouton Supprimer
        NeoButton(
          label: 'Supprimer',
          color: AppColors.error,
          fullWidth: true,
          onPressed: onDelete,
        ),
      ],
    );
  }
}

/// Dialog de confirmation de suppression
class _DeleteConfirmDialog extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return Dialog(
      backgroundColor: Colors.transparent,
      child: NeoCard(
        color: AppColors.cream,
        style: NeoCardStyle.elevated,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            // Titre
            Text(
              'Supprimer l\'evenement ?',
              style: TextStyle(
                fontFamily: 'Syne',
                fontSize: 20,
                fontWeight: FontWeight.w700,
                color: AppColors.border,
              ),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: NeoBrutalTheme.paddingM),

            // Message
            Text(
              'Cette action est irreversible. L\'evenement sera supprime definitivement.',
              style: TextStyle(
                fontFamily: 'Space Mono',
                fontSize: 13,
                color: AppColors.border.withValues(alpha: 0.8),
              ),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: NeoBrutalTheme.paddingXL),

            // Boutons
            Row(
              children: [
                Expanded(
                  child: NeoButton(
                    label: 'Annuler',
                    color: AppColors.white,
                    onPressed: () => Navigator.of(context).pop(false),
                  ),
                ),
                const SizedBox(width: NeoBrutalTheme.paddingM),
                Expanded(
                  child: NeoButton(
                    label: 'Supprimer',
                    color: AppColors.error,
                    onPressed: () => Navigator.of(context).pop(true),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
