import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:intl/intl.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/neo_brutal_theme.dart';
import '../../../core/widgets/bottom_sheet.dart';
import '../../../core/widgets/neo_button.dart';
import '../../../core/widgets/neo_chip.dart';
import '../../../core/widgets/neo_input.dart';
import '../../calendar/data/models/notif_rule.dart';

/// Options predefinies pour le delai de notification (en minutes).
const List<int> _offsetOptions = [
  5, // 5 min
  15, // 15 min
  30, // 30 min
  60, // 1h
  120, // 2h
  1440, // 1 jour
];

/// Affiche le bottom sheet pour configurer une regle de notification.
///
/// Permet de selectionner quand envoyer la notification (offset en minutes).
/// La notification est envoyee a tous les participants invites.
///
/// [eventDateTime] est la date/heure de l'evenement pour calculer l'heure de notif.
/// [onRuleCreated] est appele quand l'utilisateur valide sa selection.
Future<void> showNotifRulePickerSheet({
  required BuildContext context,
  required void Function(NotifRule rule) onRuleCreated,
  DateTime? eventDateTime,
}) {
  return showNeoBottomSheet(
    context: context,
    builder: (context) => NotifRulePickerSheet(
      onRuleCreated: onRuleCreated,
      eventDateTime: eventDateTime,
    ),
  );
}

/// Widget du contenu du NotifRulePickerSheet.
class NotifRulePickerSheet extends StatefulWidget {
  const NotifRulePickerSheet({
    super.key,
    required this.onRuleCreated,
    this.eventDateTime,
  });

  final void Function(NotifRule rule) onRuleCreated;
  final DateTime? eventDateTime;

  @override
  State<NotifRulePickerSheet> createState() => _NotifRulePickerSheetState();
}

class _NotifRulePickerSheetState extends State<NotifRulePickerSheet> {
  int? _selectedOffset;
  bool _isCustomMode = false;

  bool get _canSubmit => _selectedOffset != null;

  String _getOffsetLabel(int minutes) {
    if (minutes < 60) {
      return '$minutes min';
    } else if (minutes < 1440) {
      final hours = minutes ~/ 60;
      return '${hours}h';
    } else {
      final days = minutes ~/ 1440;
      return days == 1 ? '1 jour' : '$days jours';
    }
  }

  /// Calcule l'heure de notification basee sur l'heure de l'evenement
  String? _getNotificationTimeLabel() {
    if (widget.eventDateTime == null || _selectedOffset == null) return null;

    final notifTime =
        widget.eventDateTime!.subtract(Duration(minutes: _selectedOffset!));
    return DateFormat('HH:mm', 'fr_FR').format(notifTime);
  }

  void _openCustomPicker() {
    showNeoBottomSheet(
      context: context,
      builder: (ctx) => _CustomOffsetPicker(
        eventDateTime: widget.eventDateTime,
        onOffsetSelected: (minutes) {
          setState(() {
            _selectedOffset = minutes;
            _isCustomMode = true;
          });
        },
      ),
    );
  }

  void _onSubmit() {
    if (!_canSubmit) return;

    final rule = NotifRule(offsetMinutes: _selectedOffset!);

    widget.onRuleCreated(rule);
    Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) {
    final textTheme = Theme.of(context).textTheme;
    final notifTimeLabel = _getNotificationTimeLabel();

    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Titre
        Text(
          'Ajouter un rappel',
          style: textTheme.titleMedium?.copyWith(
            fontWeight: FontWeight.w600,
          ),
        ),
        const SizedBox(height: NeoBrutalTheme.paddingXL),

        // Section "Quand ?"
        Text(
          'Quand ?',
          style: textTheme.titleSmall?.copyWith(
            fontWeight: FontWeight.w600,
            color: AppColors.border,
          ),
        ),
        const SizedBox(height: NeoBrutalTheme.paddingM),

        // Chips pour le delai + bouton personnaliser
        Wrap(
          spacing: NeoBrutalTheme.paddingS,
          runSpacing: NeoBrutalTheme.paddingS,
          children: [
            // Options predefinies
            ..._offsetOptions.map((offset) {
              return NeoChip(
                label: _getOffsetLabel(offset),
                isSelected: _selectedOffset == offset && !_isCustomMode,
                color: AppColors.peach,
                onSelected: (_) {
                  setState(() {
                    _selectedOffset = offset;
                    _isCustomMode = false;
                  });
                },
              );
            }),
            // Bouton personnaliser
            NeoChip(
              label: _isCustomMode && _selectedOffset != null
                  ? _getOffsetLabel(_selectedOffset!)
                  : 'Autre...',
              isSelected: _isCustomMode,
              color: AppColors.lavender,
              icon: Icons.edit,
              onSelected: (_) => _openCustomPicker(),
            ),
          ],
        ),

        // Affichage de l'heure de notification calculee
        if (notifTimeLabel != null) ...[
          const SizedBox(height: NeoBrutalTheme.paddingM),
          Container(
            padding: const EdgeInsets.symmetric(
              horizontal: NeoBrutalTheme.paddingM,
              vertical: NeoBrutalTheme.paddingS,
            ),
            decoration: BoxDecoration(
              color: AppColors.mint.withValues(alpha: 0.2),
              borderRadius: NeoBrutalTheme.radiusSmall,
              border: Border.all(
                color: AppColors.border.withValues(alpha: 0.3),
                width: 1,
              ),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(
                  Icons.notifications_outlined,
                  size: 16,
                  color: AppColors.border.withValues(alpha: 0.7),
                ),
                const SizedBox(width: NeoBrutalTheme.paddingS),
                Text(
                  'Notification a $notifTimeLabel',
                  style: TextStyle(
                    fontFamily: 'Space Mono',
                    fontSize: 12,
                    color: AppColors.border.withValues(alpha: 0.7),
                  ),
                ),
              ],
            ),
          ),
        ],
        const SizedBox(height: NeoBrutalTheme.paddingXL),

        // Bouton de validation
        NeoButton(
          label: 'Ajouter le rappel \u2713',
          color: AppColors.success,
          fullWidth: true,
          enabled: _canSubmit,
          onPressed: _canSubmit ? _onSubmit : null,
        ),

        // Padding bottom pour safe area
        SizedBox(height: MediaQuery.of(context).padding.bottom),
      ],
    );
  }
}

/// Picker pour saisir une duree personnalisee avec jours + heures + minutes.
class _CustomOffsetPicker extends StatefulWidget {
  const _CustomOffsetPicker({
    required this.onOffsetSelected,
    this.eventDateTime,
  });

  final void Function(int minutes) onOffsetSelected;
  final DateTime? eventDateTime;

  @override
  State<_CustomOffsetPicker> createState() => _CustomOffsetPickerState();
}

class _CustomOffsetPickerState extends State<_CustomOffsetPicker> {
  final _daysController = TextEditingController();
  final _hoursController = TextEditingController();
  final _minutesController = TextEditingController();

  /// Calcule le nombre total de minutes
  int? get _computedMinutes {
    final days = int.tryParse(_daysController.text) ?? 0;
    final hours = int.tryParse(_hoursController.text) ?? 0;
    final minutes = int.tryParse(_minutesController.text) ?? 0;
    final total = days * 1440 + hours * 60 + minutes;
    return total > 0 ? total : null;
  }

  bool get _canSubmit => _computedMinutes != null;

  /// Calcule la date/heure de notification
  DateTime? get _notificationDateTime {
    final totalMinutes = _computedMinutes;
    if (totalMinutes == null || widget.eventDateTime == null) return null;
    return widget.eventDateTime!.subtract(Duration(minutes: totalMinutes));
  }

  /// Genere le label de la date/heure de notification
  String? get _notificationLabel {
    final notifDateTime = _notificationDateTime;
    if (notifDateTime == null) return null;

    final eventDate = widget.eventDateTime!;

    // Format de la date
    String dateLabel;
    if (notifDateTime.year == eventDate.year &&
        notifDateTime.month == eventDate.month &&
        notifDateTime.day == eventDate.day) {
      dateLabel = 'le jour J';
    } else {
      dateLabel = 'le ${DateFormat('dd/MM', 'fr_FR').format(notifDateTime)}';
    }

    // Format de l'heure
    final timeLabel = DateFormat('HH:mm', 'fr_FR').format(notifDateTime);

    return '$dateLabel a $timeLabel';
  }

  void _onSubmit() {
    final minutes = _computedMinutes;
    if (minutes == null) return;

    widget.onOffsetSelected(minutes);
    Navigator.pop(context);
  }

  @override
  void dispose() {
    _hoursController.dispose();
    _minutesController.dispose();
    _daysController.dispose();
    super.dispose();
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
          'Delai personnalise',
          style: textTheme.titleMedium?.copyWith(
            fontWeight: FontWeight.w600,
          ),
        ),
        const SizedBox(height: NeoBrutalTheme.paddingXL),

        // Champs jours / heures / minutes
        Row(
          children: [
            // Champ jours
            SizedBox(
              width: 55,
              child: NeoInput(
                label: '',
                controller: _daysController,
                hintText: '0',
                keyboardType: TextInputType.number,
                inputFormatters: [
                  FilteringTextInputFormatter.digitsOnly,
                  LengthLimitingTextInputFormatter(2),
                ],
                onChanged: (_) => setState(() {}),
              ),
            ),
            const SizedBox(width: NeoBrutalTheme.paddingXS),
            Text(
              'j',
              style: TextStyle(
                fontFamily: 'Space Mono',
                fontSize: 14,
                fontWeight: FontWeight.w700,
                color: AppColors.border,
              ),
            ),
            const SizedBox(width: NeoBrutalTheme.paddingM),
            // Champ heures
            SizedBox(
              width: 55,
              child: NeoInput(
                label: '',
                controller: _hoursController,
                hintText: '0',
                keyboardType: TextInputType.number,
                inputFormatters: [
                  FilteringTextInputFormatter.digitsOnly,
                  LengthLimitingTextInputFormatter(2),
                  _MaxValueInputFormatter(23),
                ],
                onChanged: (_) => setState(() {}),
              ),
            ),
            const SizedBox(width: NeoBrutalTheme.paddingXS),
            Text(
              'h',
              style: TextStyle(
                fontFamily: 'Space Mono',
                fontSize: 14,
                fontWeight: FontWeight.w700,
                color: AppColors.border,
              ),
            ),
            const SizedBox(width: NeoBrutalTheme.paddingM),
            // Champ minutes
            SizedBox(
              width: 55,
              child: NeoInput(
                label: '',
                controller: _minutesController,
                hintText: '0',
                keyboardType: TextInputType.number,
                inputFormatters: [
                  FilteringTextInputFormatter.digitsOnly,
                  LengthLimitingTextInputFormatter(2),
                  _MaxValueInputFormatter(59),
                ],
                onChanged: (_) => setState(() {}),
              ),
            ),
            const SizedBox(width: NeoBrutalTheme.paddingXS),
            Text(
              'min',
              style: TextStyle(
                fontFamily: 'Space Mono',
                fontSize: 14,
                fontWeight: FontWeight.w700,
                color: AppColors.border,
              ),
            ),
          ],
        ),

        // Preview de la date/heure de notification
        if (_notificationLabel != null) ...[
          const SizedBox(height: NeoBrutalTheme.paddingM),
          Container(
            padding: const EdgeInsets.symmetric(
              horizontal: NeoBrutalTheme.paddingM,
              vertical: NeoBrutalTheme.paddingS,
            ),
            decoration: BoxDecoration(
              color: AppColors.mint.withValues(alpha: 0.2),
              borderRadius: NeoBrutalTheme.radiusSmall,
              border: Border.all(
                color: AppColors.border.withValues(alpha: 0.3),
                width: 1,
              ),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(
                  Icons.notifications_outlined,
                  size: 16,
                  color: AppColors.border.withValues(alpha: 0.7),
                ),
                const SizedBox(width: NeoBrutalTheme.paddingS),
                Text(
                  'Notif $_notificationLabel',
                  style: TextStyle(
                    fontFamily: 'Space Mono',
                    fontSize: 12,
                    color: AppColors.border.withValues(alpha: 0.7),
                  ),
                ),
              ],
            ),
          ),
        ],

        const SizedBox(height: NeoBrutalTheme.paddingXL),

        // Bouton de validation
        NeoButton(
          label: 'Valider',
          color: AppColors.success,
          fullWidth: true,
          enabled: _canSubmit,
          onPressed: _canSubmit ? _onSubmit : null,
        ),

        // Padding bottom pour safe area
        SizedBox(height: MediaQuery.of(context).padding.bottom),
      ],
    );
  }
}

/// InputFormatter qui limite la valeur maximale d'un nombre.
class _MaxValueInputFormatter extends TextInputFormatter {
  _MaxValueInputFormatter(this.maxValue);

  final int maxValue;

  @override
  TextEditingValue formatEditUpdate(
    TextEditingValue oldValue,
    TextEditingValue newValue,
  ) {
    if (newValue.text.isEmpty) return newValue;

    final intValue = int.tryParse(newValue.text);
    if (intValue == null) return oldValue;

    if (intValue > maxValue) {
      return TextEditingValue(
        text: maxValue.toString(),
        selection: TextSelection.collapsed(offset: maxValue.toString().length),
      );
    }

    return newValue;
  }
}
