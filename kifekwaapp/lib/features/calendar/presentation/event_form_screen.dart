import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/neo_brutal_theme.dart';
import '../../../core/widgets/back_header.dart';
import '../../../core/widgets/neo_button.dart';
import '../../../core/widgets/neo_chip.dart';
import '../../../core/widgets/neo_input.dart';
import '../../../core/widgets/neo_textarea.dart';
import '../data/event_providers.dart';
import '../data/models/event_response.dart';
import '../data/models/notif_rule.dart';
import '../../shared/modals/color_picker_sheet.dart';
import '../../shared/modals/notif_rule_picker_sheet.dart';
import '../../shared/modals/group_selection_sheet.dart';
import '../../shared/modals/recurrence_picker_sheet.dart';
import '../data/models/recurrence_rule.dart';
import 'widgets/form_section_card.dart';

/// EventFormScreen - Formulaire unifie pour creer/modifier Event ou Period.
///
/// Le type (Event ou Period) est determine par le parametre `isPeriod`,
/// qui est passe via la route (query param ou route path).
///
/// En mode creation: titre "Nouvel evenement" ou "Nouvelle periode"
/// En mode edition: titre "Modifier"
class EventFormScreen extends ConsumerStatefulWidget {
  const EventFormScreen({
    super.key,
    required this.isPeriod,
    this.editId,
  });

  /// True si on cree/modifie une Period, false pour un Event
  final bool isPeriod;

  /// ID de l'element a modifier (null = mode creation)
  final String? editId;

  @override
  ConsumerState<EventFormScreen> createState() => _EventFormScreenState();
}

class _EventFormScreenState extends ConsumerState<EventFormScreen> {
  /// Sera utilise dans FRONT-030 pour le chargement des donnees en mode edit
  // ignore: prefer_final_fields, unused_field
  bool _isLoading = false;

  // Controllers pour les champs de saisie
  final _titleController = TextEditingController();
  final _descriptionController = TextEditingController();
  final _locationController = TextEditingController();

  // Etat du formulaire Event
  bool _isAllDay = false;
  DateTime _startDate = DateTime.now();
  TimeOfDay _startTime = TimeOfDay.now();
  DateTime _endDate = DateTime.now();
  TimeOfDay _endTime = TimeOfDay(
    hour: TimeOfDay.now().hour + 1,
    minute: TimeOfDay.now().minute,
  );

  // Liste des groupes selectionnes
  List<GroupItem> _selectedGroups = [];

  // Liste des regles de notification
  final List<NotifRule> _notifRules = [];

  // Couleur selectionnee (defaut: skyBlue)
  Color _selectedColor = AppColors.skyBlue;

  // Recurrence
  RecurrenceRule? _recurrence;
  bool _isRecurrenceEnabled = false;

  @override
  void dispose() {
    _titleController.dispose();
    _descriptionController.dispose();
    _locationController.dispose();
    super.dispose();
  }

  /// True si on est en mode edition
  bool get _isEditMode => widget.editId != null;

  /// Titre du header selon le mode et le type
  String get _headerTitle {
    if (_isEditMode) {
      return 'Modifier';
    }
    return widget.isPeriod ? 'Nouvelle periode' : 'Nouvel evenement';
  }

  /// Formate une date en francais
  String _formatDate(DateTime date) {
    return DateFormat('EEE d MMM yyyy', 'fr_FR').format(date);
  }

  /// Formate une heure
  String _formatTime(TimeOfDay time) {
    final hour = time.hour.toString().padLeft(2, '0');
    final minute = time.minute.toString().padLeft(2, '0');
    return '$hour:$minute';
  }

  /// Ouvre le date picker
  Future<void> _pickDate({required bool isStart}) async {
    final initialDate = isStart ? _startDate : _endDate;
    final picked = await showDatePicker(
      context: context,
      initialDate: initialDate,
      firstDate: DateTime.now().subtract(const Duration(days: 365)),
      lastDate: DateTime.now().add(const Duration(days: 365 * 5)),
      builder: (context, child) {
        return Theme(
          data: Theme.of(context).copyWith(
            colorScheme: ColorScheme.light(
              primary: AppColors.hotPink,
              onPrimary: AppColors.white,
              surface: AppColors.cream,
              onSurface: AppColors.border,
            ),
          ),
          child: child!,
        );
      },
    );

    if (picked != null) {
      setState(() {
        if (isStart) {
          _startDate = picked;
          // Si la date de fin est avant la date de debut, l'ajuster
          if (_endDate.isBefore(_startDate)) {
            _endDate = _startDate;
          }
        } else {
          _endDate = picked;
        }
      });
    }
  }

  /// Ouvre le time picker
  Future<void> _pickTime({required bool isStart}) async {
    final initialTime = isStart ? _startTime : _endTime;
    final picked = await showTimePicker(
      context: context,
      initialTime: initialTime,
      builder: (context, child) {
        return Theme(
          data: Theme.of(context).copyWith(
            colorScheme: ColorScheme.light(
              primary: AppColors.hotPink,
              onPrimary: AppColors.white,
              surface: AppColors.cream,
              onSurface: AppColors.border,
            ),
          ),
          child: child!,
        );
      },
    );

    if (picked != null) {
      setState(() {
        if (isStart) {
          _startTime = picked;
        } else {
          _endTime = picked;
        }
      });
    }
  }

  /// Ouvre le sheet de selection de groupes
  void _openGroupSelectionSheet() {
    showGroupSelectionSheet(
      context: context,
      selectedGroupIds: _selectedGroups.map((g) => g.id).toSet(),
      onSelectionChanged: (groups) {
        setState(() {
          _selectedGroups = groups;
        });
      },
    );
  }

  /// Supprime un groupe de la selection
  void _removeGroup(GroupItem group) {
    setState(() {
      _selectedGroups.removeWhere((g) => g.id == group.id);
    });
  }

  /// Calcule le DateTime de l'evenement a partir des champs du formulaire
  DateTime _getEventDateTime() {
    return DateTime(
      _startDate.year,
      _startDate.month,
      _startDate.day,
      _isAllDay ? 9 : _startTime.hour, // 9h par defaut pour "toute la journee"
      _isAllDay ? 0 : _startTime.minute,
    );
  }

  /// Ouvre le sheet de configuration de notification
  void _openNotifRulePickerSheet() {
    showNotifRulePickerSheet(
      context: context,
      eventDateTime: _getEventDateTime(),
      onRuleCreated: (rule) {
        setState(() {
          _notifRules.add(rule);
        });
      },
    );
  }

  /// Supprime une regle de notification
  void _removeNotifRule(NotifRule rule) {
    setState(() {
      _notifRules.remove(rule);
    });
  }

  /// Ouvre le sheet de selection de couleur
  void _openColorPickerSheet() {
    showColorPickerSheet(
      context: context,
      selectedColor: _selectedColor,
      onColorSelected: (color) {
        setState(() => _selectedColor = color);
      },
    );
  }

  /// Validation du formulaire
  bool get _canSubmit => _titleController.text.trim().isNotEmpty;

  /// Convertit une Color Flutter en string hex (#RRGGBB)
  String _colorToHex(Color color) {
    final r = (color.r * 255).round().toRadixString(16).padLeft(2, '0');
    final g = (color.g * 255).round().toRadixString(16).padLeft(2, '0');
    final b = (color.b * 255).round().toRadixString(16).padLeft(2, '0');
    return '#${r.toUpperCase()}${g.toUpperCase()}${b.toUpperCase()}';
  }

  /// Soumet le formulaire (creation ou modification)
  Future<void> _onSubmit() async {
    if (!_canSubmit) return;

    setState(() => _isLoading = true);

    try {
      final repository = ref.read(eventRepositoryProvider);

      // Construire les datetimes
      final startDateTime = DateTime(
        _startDate.year,
        _startDate.month,
        _startDate.day,
        _isAllDay ? 0 : _startTime.hour,
        _isAllDay ? 0 : _startTime.minute,
      );
      final endDateTime = DateTime(
        _endDate.year,
        _endDate.month,
        _endDate.day,
        _isAllDay ? 23 : _endTime.hour,
        _isAllDay ? 59 : _endTime.minute,
      );

      final colorHex = _colorToHex(_selectedColor);

      if (_isEditMode) {
        // PATCH - Mise a jour
        await repository.updateEvent(
          widget.editId!,
          EventUpdate(
            title: _titleController.text.trim(),
            description: _descriptionController.text.trim(),
            location: _locationController.text.trim(),
            startDatetime: startDateTime,
            endDatetime: endDateTime,
            allDay: _isAllDay,
            color: colorHex,
            recurrence: _isRecurrenceEnabled ? _recurrence : null,
            invitedGroups: _selectedGroups.map((g) => g.id).toList(),
            notificationRules: _notifRules,
          ),
        );
      } else {
        // POST - Creation
        await repository.createEvent(
          EventCreate(
            title: _titleController.text.trim(),
            description: _descriptionController.text.trim(),
            location: _locationController.text.trim(),
            startDatetime: startDateTime,
            endDatetime: endDateTime,
            allDay: _isAllDay,
            color: colorHex,
            recurrence: _isRecurrenceEnabled ? _recurrence : null,
            invitedGroups: _selectedGroups.map((g) => g.id).toList(),
            notificationRules: _notifRules,
          ),
        );
      }

      // Invalider le cache des evenements pour rafraichir le calendrier
      ref.invalidate(eventsProvider);

      // Navigation retour
      if (mounted) context.pop();
    } catch (e) {
      // Afficher erreur
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Erreur: $e'),
            backgroundColor: AppColors.error,
          ),
        );
      }
    } finally {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.cream,
      body: SafeArea(
        child: Column(
          children: [
            // Header avec bouton retour
            BackHeader(title: _headerTitle),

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

                    // Sections conditionnelles selon le type
                    if (widget.isPeriod) ..._buildPeriodSections(),
                    if (!widget.isPeriod) ..._buildEventSections(),

                    // Espace en bas pour le scroll
                    const SizedBox(height: NeoBrutalTheme.paddingXL),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  /// Construit les sections pour un Event
  List<Widget> _buildEventSections() {
    return [
      // Section Infos (titre, description, lieu)
      _buildInfosSection(),
      const SizedBox(height: NeoBrutalTheme.paddingL),

      // Section Date/Heure
      _buildDateTimeSection(),
      const SizedBox(height: NeoBrutalTheme.paddingL),

      // Section Couleur
      FormSectionCard(
        title: 'Couleur',
        child: _buildColorSection(),
      ),
      const SizedBox(height: NeoBrutalTheme.paddingL),

      // Section Recurrence
      FormSectionCard(
        title: 'Récurrence',
        child: _buildRecurrenceSection(),
      ),
      const SizedBox(height: NeoBrutalTheme.paddingL),

      // Section Groupes
      _buildGroupsSection(),
      const SizedBox(height: NeoBrutalTheme.paddingL),

      // Section Notifications
      _buildNotificationsSection(),
      const SizedBox(height: NeoBrutalTheme.paddingXL),

      // Bouton de sauvegarde
      NeoButton(
        label: _isEditMode ? 'Enregistrer' : 'Creer l\'evenement',
        color: AppColors.success,
        fullWidth: true,
        enabled: _canSubmit && !_isLoading,
        onPressed: _canSubmit && !_isLoading ? _onSubmit : null,
      ),
    ];
  }

  /// Construit les sections pour une Period
  List<Widget> _buildPeriodSections() {
    return [
      // Section Infos (titre, description) - PAS de lieu
      FormSectionCard(
        title: 'Informations',
        child: _buildPlaceholder(
          'Titre, description',
          Icons.info_outline,
        ),
      ),
      const SizedBox(height: NeoBrutalTheme.paddingL),

      // Section Date (sans heure)
      FormSectionCard(
        title: 'Dates',
        child: _buildPlaceholder(
          'Date de debut et de fin',
          Icons.date_range,
        ),
      ),
      const SizedBox(height: NeoBrutalTheme.paddingL),

      // Section Categorie
      FormSectionCard(
        title: 'Categorie',
        child: _buildPlaceholder(
          'Vacances, Sprint, Examens...',
          Icons.category_outlined,
        ),
      ),
      const SizedBox(height: NeoBrutalTheme.paddingL),

      // Section Couleur
      FormSectionCard(
        title: 'Couleur',
        child: _buildPlaceholder(
          'Selecteur de couleur',
          Icons.palette_outlined,
        ),
      ),
      const SizedBox(height: NeoBrutalTheme.paddingL),

      // Section Recurrence (optionnel, annuel)
      FormSectionCard(
        title: 'Recurrence',
        child: _buildPlaceholder(
          'Configuration de la recurrence (annuelle)',
          Icons.repeat,
        ),
      ),
      const SizedBox(height: NeoBrutalTheme.paddingL),

      // Section Visibilite
      FormSectionCard(
        title: 'Visibilite',
        child: _buildPlaceholder(
          'Prive ou partage avec des groupes',
          Icons.visibility_outlined,
        ),
      ),
    ];
  }

  /// Section Informations (titre, description, lieu)
  Widget _buildInfosSection() {
    return FormSectionCard(
      title: 'Informations',
      child: Column(
        children: [
          NeoInput(
            label: 'Titre',
            controller: _titleController,
            hintText: 'Nom de l\'evenement',
            prefixIcon: Icons.title,
          ),
          const SizedBox(height: NeoBrutalTheme.paddingL),
          NeoTextarea(
            label: 'Description',
            controller: _descriptionController,
            hintText: 'Decrivez votre evenement...',
            minLines: 2,
            maxLines: 4,
          ),
          const SizedBox(height: NeoBrutalTheme.paddingL),
          NeoInput(
            label: 'Lieu',
            controller: _locationController,
            hintText: 'Adresse ou nom du lieu',
            prefixIcon: Icons.location_on_outlined,
          ),
        ],
      ),
    );
  }

  /// Section Date et Heure
  Widget _buildDateTimeSection() {
    return FormSectionCard(
      title: 'Date et heure',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Toggle "Toute la journee"
          Row(
            children: [
              Expanded(
                child: Text(
                  'Toute la journee',
                  style: TextStyle(
                    fontFamily: 'Space Mono',
                    fontSize: 14,
                    fontWeight: FontWeight.w600,
                    color: AppColors.border,
                  ),
                ),
              ),
              NeoChip(
                label: _isAllDay ? 'Oui' : 'Non',
                isSelected: _isAllDay,
                color: AppColors.skyBlue,
                onSelected: (selected) {
                  setState(() => _isAllDay = !_isAllDay);
                },
              ),
            ],
          ),
          const SizedBox(height: NeoBrutalTheme.paddingL),

          // Date et heure de debut
          _buildDateTimeRow(
            label: 'Debut',
            date: _startDate,
            time: _startTime,
            onDateTap: () => _pickDate(isStart: true),
            onTimeTap: _isAllDay ? null : () => _pickTime(isStart: true),
          ),
          const SizedBox(height: NeoBrutalTheme.paddingM),

          // Date et heure de fin
          _buildDateTimeRow(
            label: 'Fin',
            date: _endDate,
            time: _endTime,
            onDateTap: () => _pickDate(isStart: false),
            onTimeTap: _isAllDay ? null : () => _pickTime(isStart: false),
          ),
        ],
      ),
    );
  }

  /// Ligne date/heure avec label
  Widget _buildDateTimeRow({
    required String label,
    required DateTime date,
    required TimeOfDay time,
    required VoidCallback onDateTap,
    VoidCallback? onTimeTap,
  }) {
    return Row(
      children: [
        // Label
        SizedBox(
          width: 50,
          child: Text(
            label,
            style: TextStyle(
              fontFamily: 'Space Mono',
              fontSize: 13,
              fontWeight: FontWeight.w700,
              color: AppColors.border.withValues(alpha: 0.7),
            ),
          ),
        ),

        // Bouton date
        Expanded(
          flex: 3,
          child: _DateTimeButton(
            icon: Icons.calendar_today,
            label: _formatDate(date),
            onTap: onDateTap,
          ),
        ),
        const SizedBox(width: NeoBrutalTheme.paddingS),

        // Bouton heure (masque si toute la journee)
        if (!_isAllDay)
          Expanded(
            flex: 2,
            child: _DateTimeButton(
              icon: Icons.access_time,
              label: _formatTime(time),
              onTap: onTimeTap,
            ),
          ),
      ],
    );
  }

  /// Section Groupes
  Widget _buildGroupsSection() {
    return FormSectionCard(
      title: 'Groupes',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Liste des groupes selectionnes
          if (_selectedGroups.isNotEmpty) ...[
            Wrap(
              spacing: NeoBrutalTheme.paddingS,
              runSpacing: NeoBrutalTheme.paddingS,
              children: _selectedGroups.map((group) {
                return NeoChip(
                  label: group.name,
                  isSelected: true,
                  color: AppColors.skyBlue,
                  icon: Icons.close,
                  onSelected: (_) => _removeGroup(group),
                );
              }).toList(),
            ),
            const SizedBox(height: NeoBrutalTheme.paddingM),
          ],

          // Message si aucun groupe
          if (_selectedGroups.isEmpty)
            Padding(
              padding: const EdgeInsets.only(bottom: NeoBrutalTheme.paddingM),
              child: Text(
                'Aucun groupe selectionne',
                style: TextStyle(
                  fontFamily: 'Space Mono',
                  fontSize: 13,
                  color: AppColors.border.withValues(alpha: 0.5),
                ),
              ),
            ),

          // Bouton "+ Groupe"
          NeoButton(
            label: '+ Groupe',
            color: AppColors.mint,
            size: NeoButtonSize.small,
            onPressed: _openGroupSelectionSheet,
          ),
        ],
      ),
    );
  }

  /// Section Notifications
  Widget _buildNotificationsSection() {
    return FormSectionCard(
      title: 'Notifications',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Liste des regles
          if (_notifRules.isNotEmpty) ...[
            ..._notifRules.map((rule) {
              return Padding(
                padding: const EdgeInsets.only(bottom: NeoBrutalTheme.paddingS),
                child: _NotifRuleChip(
                  rule: rule,
                  onRemove: () => _removeNotifRule(rule),
                ),
              );
            }),
            const SizedBox(height: NeoBrutalTheme.paddingS),
          ],

          // Message si aucune regle
          if (_notifRules.isEmpty)
            Padding(
              padding: const EdgeInsets.only(bottom: NeoBrutalTheme.paddingM),
              child: Text(
                'Aucun rappel configure',
                style: TextStyle(
                  fontFamily: 'Space Mono',
                  fontSize: 13,
                  color: AppColors.border.withValues(alpha: 0.5),
                ),
              ),
            ),

          // Bouton "+ Rappel"
          NeoButton(
            label: '+ Rappel',
            color: AppColors.peach,
            size: NeoButtonSize.small,
            onPressed: _openNotifRulePickerSheet,
          ),
        ],
      ),
    );
  }

  /// Section Couleur avec previsualisation et ouverture du picker
  Widget _buildColorSection() {
    return GestureDetector(
      onTap: _openColorPickerSheet,
      child: Row(
        children: [
          // Carre de previsualisation
          Container(
            width: 32,
            height: 32,
            decoration: BoxDecoration(
              color: _selectedColor,
              borderRadius: NeoBrutalTheme.radiusSmall,
              border: Border.all(
                color: AppColors.border,
                width: NeoBrutalTheme.borderWidth,
              ),
              boxShadow: [
                BoxShadow(
                  color: AppColors.shadow,
                  offset: NeoBrutalTheme.shadowOffsetSmall,
                  blurRadius: 0,
                  spreadRadius: 0,
                ),
              ],
            ),
          ),
          const SizedBox(width: NeoBrutalTheme.paddingM),

          // Texte
          Expanded(
            child: Text(
              'Appuyez pour changer',
              style: TextStyle(
                fontFamily: 'Space Mono',
                fontSize: 13,
                color: AppColors.border.withValues(alpha: 0.7),
              ),
            ),
          ),

          // Chevron
          Icon(
            Icons.chevron_right,
            size: 20,
            color: AppColors.border.withValues(alpha: 0.5),
          ),
        ],
      ),
    );
  }

  /// Ouvre le sheet de configuration de recurrence
  void _openRecurrencePickerSheet() {
    showRecurrencePickerSheet(
      context: context,
      initialRule: _recurrence,
      onRuleCreated: (rule) {
        setState(() {
          _recurrence = rule;
        });
      },
    );
  }

  /// Section Recurrence avec toggle et resume
  Widget _buildRecurrenceSection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Toggle Activee/Non
        Row(
          children: [
            Expanded(
              child: Text(
                'Repeter',
                style: TextStyle(
                  fontFamily: 'Space Mono',
                  fontSize: 14,
                  fontWeight: FontWeight.w600,
                  color: AppColors.border,
                ),
              ),
            ),
            NeoChip(
              label: _isRecurrenceEnabled ? 'Activee' : 'Non',
              isSelected: _isRecurrenceEnabled,
              color: AppColors.mint,
              onSelected: (selected) {
                setState(() {
                  _isRecurrenceEnabled = !_isRecurrenceEnabled;
                  if (!_isRecurrenceEnabled) {
                    _recurrence = null;
                  }
                });
              },
            ),
          ],
        ),

        // Bandeau resume cliquable (si active)
        if (_isRecurrenceEnabled) ...[
          const SizedBox(height: NeoBrutalTheme.paddingM),
          GestureDetector(
            onTap: _openRecurrencePickerSheet,
            child: Container(
              width: double.infinity,
              padding: const EdgeInsets.all(NeoBrutalTheme.paddingM),
              decoration: BoxDecoration(
                color: AppColors.mint.withValues(alpha: 0.2),
                borderRadius: NeoBrutalTheme.radiusSmall,
                border: Border.all(
                  color: AppColors.border,
                  width: NeoBrutalTheme.borderWidthThin,
                ),
              ),
              child: Row(
                children: [
                  Icon(
                    Icons.repeat,
                    size: 18,
                    color: AppColors.border.withValues(alpha: 0.7),
                  ),
                  const SizedBox(width: NeoBrutalTheme.paddingS),
                  Expanded(
                    child: Text(
                      _recurrence?.summary ?? 'Configurer la recurrence',
                      style: TextStyle(
                        fontFamily: 'Space Mono',
                        fontSize: 13,
                        fontWeight: FontWeight.w600,
                        color: AppColors.border.withValues(alpha: 0.8),
                      ),
                    ),
                  ),
                  Icon(
                    Icons.chevron_right,
                    size: 20,
                    color: AppColors.border.withValues(alpha: 0.5),
                  ),
                ],
              ),
            ),
          ),
        ],
      ],
    );
  }

  /// Construit un widget placeholder pour les sections non implementees
  Widget _buildPlaceholder(String text, IconData icon) {
    return Row(
      children: [
        Icon(
          icon,
          size: 20,
          color: AppColors.border.withValues(alpha: 0.5),
        ),
        const SizedBox(width: NeoBrutalTheme.paddingM),
        Expanded(
          child: Text(
            text,
            style: TextStyle(
              fontFamily: 'Space Mono',
              fontSize: 13,
              color: AppColors.border.withValues(alpha: 0.6),
            ),
          ),
        ),
      ],
    );
  }
}

/// Bouton pour selectionner date ou heure
class _DateTimeButton extends StatelessWidget {
  const _DateTimeButton({
    required this.icon,
    required this.label,
    this.onTap,
  });

  final IconData icon;
  final String label;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(
          horizontal: NeoBrutalTheme.paddingM,
          vertical: NeoBrutalTheme.paddingS,
        ),
        decoration: BoxDecoration(
          color: AppColors.white,
          borderRadius: NeoBrutalTheme.radiusSmall,
          border: Border.all(
            color: AppColors.border,
            width: NeoBrutalTheme.borderWidthThin,
          ),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              icon,
              size: 16,
              color: AppColors.border.withValues(alpha: 0.7),
            ),
            const SizedBox(width: NeoBrutalTheme.paddingS),
            Expanded(
              child: Text(
                label,
                style: TextStyle(
                  fontFamily: 'Space Mono',
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                  color: AppColors.border,
                ),
                overflow: TextOverflow.ellipsis,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Chip affichant une regle de notification avec bouton de suppression
class _NotifRuleChip extends StatelessWidget {
  const _NotifRuleChip({
    required this.rule,
    required this.onRemove,
  });

  final NotifRule rule;
  final VoidCallback onRemove;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        // Info de la regle
        Expanded(
          child: Container(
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
          ),
        ),
        const SizedBox(width: NeoBrutalTheme.paddingS),

        // Bouton supprimer
        GestureDetector(
          onTap: onRemove,
          child: Container(
            padding: const EdgeInsets.all(NeoBrutalTheme.paddingS),
            decoration: BoxDecoration(
              color: AppColors.coral.withValues(alpha: 0.3),
              borderRadius: NeoBrutalTheme.radiusSmall,
              border: Border.all(
                color: AppColors.border,
                width: NeoBrutalTheme.borderWidthThin,
              ),
            ),
            child: Icon(
              Icons.close,
              size: 16,
              color: AppColors.border,
            ),
          ),
        ),
      ],
    );
  }
}
