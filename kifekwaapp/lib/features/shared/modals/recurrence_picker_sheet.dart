import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:intl/intl.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/neo_brutal_theme.dart';
import '../../../core/widgets/bottom_sheet.dart';
import '../../../core/widgets/neo_button.dart';
import '../../../core/widgets/neo_chip.dart';
import '../../../core/widgets/neo_input.dart';
import '../../calendar/data/models/recurrence_rule.dart';

/// Labels pour les jours de la semaine (L M M J V S D).
const List<String> _dayLabels = ['L', 'M', 'M', 'J', 'V', 'S', 'D'];

/// Options de fin de recurrence.
enum _EndMode {
  never,
  untilDate,
  afterOccurrences,
}

/// Affiche le bottom sheet pour configurer une regle de recurrence.
///
/// [initialRule] permet de pre-remplir le formulaire avec une regle existante.
/// [onRuleCreated] est appele quand l'utilisateur valide sa selection.
Future<void> showRecurrencePickerSheet({
  required BuildContext context,
  required void Function(RecurrenceRule rule) onRuleCreated,
  RecurrenceRule? initialRule,
}) {
  return showNeoBottomSheet(
    context: context,
    builder: (context) => RecurrencePickerSheet(
      onRuleCreated: onRuleCreated,
      initialRule: initialRule,
    ),
  );
}

/// Widget du contenu du RecurrencePickerSheet.
class RecurrencePickerSheet extends StatefulWidget {
  const RecurrencePickerSheet({
    super.key,
    required this.onRuleCreated,
    this.initialRule,
  });

  final void Function(RecurrenceRule rule) onRuleCreated;
  final RecurrenceRule? initialRule;

  @override
  State<RecurrencePickerSheet> createState() => _RecurrencePickerSheetState();
}

class _RecurrencePickerSheetState extends State<RecurrencePickerSheet> {
  late RecurrenceFrequency _frequency;
  late int _interval;
  late List<int> _selectedDays;
  late _EndMode _endMode;
  DateTime? _endDate;
  int? _maxOccurrences;

  final _occurrencesController = TextEditingController();

  @override
  void initState() {
    super.initState();
    final rule = widget.initialRule;
    if (rule != null) {
      _frequency = rule.frequency;
      _interval = rule.interval;
      _selectedDays = List.from(rule.daysOfWeek);
      if (rule.endDate != null) {
        _endMode = _EndMode.untilDate;
        _endDate = rule.endDate;
      } else if (rule.maxOccurrences != null) {
        _endMode = _EndMode.afterOccurrences;
        _maxOccurrences = rule.maxOccurrences;
        _occurrencesController.text = rule.maxOccurrences.toString();
      } else {
        _endMode = _EndMode.never;
      }
    } else {
      _frequency = RecurrenceFrequency.weekly;
      _interval = 1;
      _selectedDays = [];
      _endMode = _EndMode.never;
    }
  }

  @override
  void dispose() {
    _occurrencesController.dispose();
    super.dispose();
  }

  /// Label pour la frequence.
  String _getFrequencyLabel(RecurrenceFrequency freq) {
    switch (freq) {
      case RecurrenceFrequency.daily:
        return 'Jour';
      case RecurrenceFrequency.weekly:
        return 'Semaine';
      case RecurrenceFrequency.monthly:
        return 'Mois';
      case RecurrenceFrequency.yearly:
        return 'Année';
    }
  }

  /// Label pour l'intervalle avec unite.
  String _getIntervalLabel() {
    final plural = _interval > 1 ? 's' : '';
    switch (_frequency) {
      case RecurrenceFrequency.daily:
        return 'Tous les $_interval jour$plural';
      case RecurrenceFrequency.weekly:
        return 'Toutes les $_interval semaine$plural';
      case RecurrenceFrequency.monthly:
        return 'Tous les $_interval mois';
      case RecurrenceFrequency.yearly:
        return 'Tous les $_interval an${_interval > 1 ? 's' : ''}';
    }
  }

  /// Genere le resume textuel de la recurrence.
  String _getSummary() {
    final buffer = StringBuffer('\u21bb ');

    // Frequence + intervalle
    buffer.write(_getIntervalLabel());

    // Jours de la semaine (si weekly et jours selectionnes)
    if (_frequency == RecurrenceFrequency.weekly && _selectedDays.isNotEmpty) {
      final sortedDays = List<int>.from(_selectedDays)..sort();
      final dayNames = sortedDays.map((d) => _dayLabels[d]).join(', ');
      buffer.write(', le $dayNames');
    }

    // Fin de recurrence
    switch (_endMode) {
      case _EndMode.never:
        // Rien a ajouter
        break;
      case _EndMode.untilDate:
        if (_endDate != null) {
          final dateStr = DateFormat('dd/MM/yyyy', 'fr_FR').format(_endDate!);
          buffer.write(', jusqu\'au $dateStr');
        }
        break;
      case _EndMode.afterOccurrences:
        final count = int.tryParse(_occurrencesController.text) ?? _maxOccurrences;
        if (count != null && count > 0) {
          buffer.write(', $count fois');
        }
        break;
    }

    return buffer.toString();
  }

  void _incrementInterval() {
    if (_interval < 365) {
      setState(() => _interval++);
    }
  }

  void _decrementInterval() {
    if (_interval > 1) {
      setState(() => _interval--);
    }
  }

  void _toggleDay(int day) {
    setState(() {
      if (_selectedDays.contains(day)) {
        _selectedDays.remove(day);
      } else {
        _selectedDays.add(day);
      }
    });
  }

  Future<void> _pickEndDate() async {
    final now = DateTime.now();
    final picked = await showDatePicker(
      context: context,
      initialDate: _endDate ?? now.add(const Duration(days: 30)),
      firstDate: now,
      lastDate: now.add(const Duration(days: 365 * 5)),
      locale: const Locale('fr', 'FR'),
      builder: (context, child) {
        return Theme(
          data: Theme.of(context).copyWith(
            colorScheme: ColorScheme.light(
              primary: AppColors.lavender,
              onPrimary: AppColors.border,
              surface: AppColors.cream,
              onSurface: AppColors.border,
            ),
          ),
          child: child!,
        );
      },
    );
    if (picked != null) {
      setState(() => _endDate = picked);
    }
  }

  void _onSubmit() {
    // Construire la regle de recurrence
    DateTime? endDate;
    int? maxOccurrences;

    switch (_endMode) {
      case _EndMode.never:
        break;
      case _EndMode.untilDate:
        endDate = _endDate;
        break;
      case _EndMode.afterOccurrences:
        maxOccurrences = int.tryParse(_occurrencesController.text);
        break;
    }

    final rule = RecurrenceRule(
      frequency: _frequency,
      interval: _interval,
      daysOfWeek: _frequency == RecurrenceFrequency.weekly ? _selectedDays : [],
      endDate: endDate,
      maxOccurrences: maxOccurrences,
    );

    widget.onRuleCreated(rule);
    Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) {
    final textTheme = Theme.of(context).textTheme;

    return SingleChildScrollView(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Titre
          Text(
            'Récurrence',
            style: textTheme.titleMedium?.copyWith(
              fontWeight: FontWeight.w600,
            ),
          ),
          const SizedBox(height: NeoBrutalTheme.paddingXL),

          // Section Frequence
          _buildSectionTitle('Frequence'),
          const SizedBox(height: NeoBrutalTheme.paddingM),
          Wrap(
            spacing: NeoBrutalTheme.paddingS,
            runSpacing: NeoBrutalTheme.paddingS,
            children: RecurrenceFrequency.values.map((freq) {
              return NeoChip(
                label: _getFrequencyLabel(freq),
                isSelected: _frequency == freq,
                color: AppColors.mint,
                onSelected: (_) {
                  setState(() => _frequency = freq);
                },
              );
            }).toList(),
          ),
          const SizedBox(height: NeoBrutalTheme.paddingXL),

          // Section Intervalle
          _buildSectionTitle('Intervalle'),
          const SizedBox(height: NeoBrutalTheme.paddingM),
          _buildIntervalStepper(),
          const SizedBox(height: NeoBrutalTheme.paddingXL),

          // Section Jours (si weekly)
          if (_frequency == RecurrenceFrequency.weekly) ...[
            _buildSectionTitle('Jours de la semaine'),
            const SizedBox(height: NeoBrutalTheme.paddingM),
            _buildDaysSelector(),
            const SizedBox(height: NeoBrutalTheme.paddingXL),
          ],

          // Section Fin
          _buildSectionTitle('Fin de recurrence'),
          const SizedBox(height: NeoBrutalTheme.paddingM),
          _buildEndModeSelector(),
          const SizedBox(height: NeoBrutalTheme.paddingXL),

          // Bandeau resume
          _buildSummaryBanner(),
          const SizedBox(height: NeoBrutalTheme.paddingXL),

          // Bouton de validation
          NeoButton(
            label: 'Confirmer \u2713',
            color: AppColors.success,
            fullWidth: true,
            onPressed: _onSubmit,
          ),

          // Padding bottom pour safe area
          SizedBox(height: MediaQuery.of(context).padding.bottom),
        ],
      ),
    );
  }

  Widget _buildSectionTitle(String title) {
    return Text(
      title,
      style: TextStyle(
        fontFamily: 'Space Mono',
        fontSize: 14,
        fontWeight: FontWeight.w600,
        color: AppColors.border,
      ),
    );
  }

  Widget _buildIntervalStepper() {
    return Row(
      children: [
        // Bouton -
        _StepperButton(
          icon: Icons.remove,
          onPressed: _interval > 1 ? _decrementInterval : null,
        ),
        const SizedBox(width: NeoBrutalTheme.paddingM),
        // Valeur
        Container(
          width: 48,
          height: 48,
          decoration: BoxDecoration(
            color: AppColors.white,
            borderRadius: NeoBrutalTheme.radiusSmall,
            border: Border.all(
              color: AppColors.border,
              width: NeoBrutalTheme.borderWidthThin,
            ),
          ),
          child: Center(
            child: Text(
              _interval.toString(),
              style: TextStyle(
                fontFamily: 'Space Mono',
                fontSize: 18,
                fontWeight: FontWeight.w700,
                color: AppColors.border,
              ),
            ),
          ),
        ),
        const SizedBox(width: NeoBrutalTheme.paddingM),
        // Bouton +
        _StepperButton(
          icon: Icons.add,
          onPressed: _interval < 365 ? _incrementInterval : null,
        ),
        const SizedBox(width: NeoBrutalTheme.paddingL),
        // Label dynamique
        Expanded(
          child: Text(
            _getIntervalLabel(),
            style: TextStyle(
              fontFamily: 'Space Mono',
              fontSize: 13,
              fontWeight: FontWeight.w600,
              color: AppColors.border.withValues(alpha: 0.7),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildDaysSelector() {
    return Wrap(
      spacing: NeoBrutalTheme.paddingS,
      runSpacing: NeoBrutalTheme.paddingS,
      children: List.generate(7, (index) {
        return NeoChip(
          label: _dayLabels[index],
          isSelected: _selectedDays.contains(index),
          color: AppColors.skyBlue,
          small: true,
          onSelected: (_) => _toggleDay(index),
        );
      }),
    );
  }

  Widget _buildEndModeSelector() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Wrap(
          spacing: NeoBrutalTheme.paddingS,
          runSpacing: NeoBrutalTheme.paddingS,
          children: [
            NeoChip(
              label: 'Jamais',
              isSelected: _endMode == _EndMode.never,
              color: AppColors.lavender,
              onSelected: (_) {
                setState(() => _endMode = _EndMode.never);
              },
            ),
            NeoChip(
              label: _endMode == _EndMode.untilDate && _endDate != null
                  ? 'Jusqu\'au ${DateFormat('dd/MM').format(_endDate!)}'
                  : 'Jusqu\'au...',
              isSelected: _endMode == _EndMode.untilDate,
              color: AppColors.lavender,
              onSelected: (_) {
                setState(() => _endMode = _EndMode.untilDate);
                _pickEndDate();
              },
            ),
            NeoChip(
              label: 'Apres N fois',
              isSelected: _endMode == _EndMode.afterOccurrences,
              color: AppColors.lavender,
              onSelected: (_) {
                setState(() => _endMode = _EndMode.afterOccurrences);
              },
            ),
          ],
        ),
        // Champ pour le nombre d'occurrences
        if (_endMode == _EndMode.afterOccurrences) ...[
          const SizedBox(height: NeoBrutalTheme.paddingM),
          Row(
            children: [
              SizedBox(
                width: 80,
                child: NeoInput(
                  label: '',
                  controller: _occurrencesController,
                  hintText: 'N',
                  keyboardType: TextInputType.number,
                  inputFormatters: [
                    FilteringTextInputFormatter.digitsOnly,
                    LengthLimitingTextInputFormatter(3),
                  ],
                  onChanged: (_) => setState(() {}),
                ),
              ),
              const SizedBox(width: NeoBrutalTheme.paddingS),
              Text(
                'occurrences',
                style: TextStyle(
                  fontFamily: 'Space Mono',
                  fontSize: 13,
                  fontWeight: FontWeight.w600,
                  color: AppColors.border.withValues(alpha: 0.7),
                ),
              ),
            ],
          ),
        ],
      ],
    );
  }

  Widget _buildSummaryBanner() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(
        horizontal: NeoBrutalTheme.paddingM,
        vertical: NeoBrutalTheme.paddingM,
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
        children: [
          Icon(
            Icons.repeat,
            size: 18,
            color: AppColors.border.withValues(alpha: 0.7),
          ),
          const SizedBox(width: NeoBrutalTheme.paddingS),
          Expanded(
            child: Text(
              _getSummary(),
              style: TextStyle(
                fontFamily: 'Space Mono',
                fontSize: 13,
                fontWeight: FontWeight.w600,
                color: AppColors.border.withValues(alpha: 0.8),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

/// Bouton pour le stepper d'intervalle.
class _StepperButton extends StatefulWidget {
  const _StepperButton({
    required this.icon,
    this.onPressed,
  });

  final IconData icon;
  final VoidCallback? onPressed;

  @override
  State<_StepperButton> createState() => _StepperButtonState();
}

class _StepperButtonState extends State<_StepperButton> {
  bool _isPressed = false;

  bool get _isEnabled => widget.onPressed != null;

  void _handleTapDown(TapDownDetails details) {
    if (!_isEnabled) return;
    setState(() => _isPressed = true);
  }

  void _handleTapUp(TapUpDetails details) {
    if (!_isEnabled) return;
    setState(() => _isPressed = false);
  }

  void _handleTapCancel() {
    if (!_isEnabled) return;
    setState(() => _isPressed = false);
  }

  void _handleTap() {
    if (!_isEnabled) return;
    widget.onPressed?.call();
  }

  @override
  Widget build(BuildContext context) {
    final offset = _isPressed
        ? NeoBrutalTheme.shadowOffsetPressed
        : NeoBrutalTheme.shadowOffsetSmall;

    final translation = _isPressed
        ? Offset(
            NeoBrutalTheme.shadowOffsetSmall.dx - NeoBrutalTheme.shadowOffsetPressed.dx,
            NeoBrutalTheme.shadowOffsetSmall.dy - NeoBrutalTheme.shadowOffsetPressed.dy,
          )
        : Offset.zero;

    return GestureDetector(
      onTapDown: _handleTapDown,
      onTapUp: _handleTapUp,
      onTapCancel: _handleTapCancel,
      onTap: _handleTap,
      child: Opacity(
        opacity: _isEnabled ? 1.0 : 0.5,
        child: AnimatedContainer(
          duration: NeoBrutalTheme.animationDurationFast,
          width: 44,
          height: 44,
          transform: Matrix4.translationValues(translation.dx, translation.dy, 0),
          decoration: BoxDecoration(
            color: AppColors.white,
            borderRadius: NeoBrutalTheme.radiusSmall,
            border: Border.all(
              color: AppColors.border,
              width: NeoBrutalTheme.borderWidthThin,
            ),
            boxShadow: _isEnabled
                ? [
                    BoxShadow(
                      color: AppColors.shadow,
                      offset: offset,
                      blurRadius: 0,
                      spreadRadius: 0,
                    ),
                  ]
                : [],
          ),
          child: Icon(
            widget.icon,
            size: 20,
            color: AppColors.border,
          ),
        ),
      ),
    );
  }
}
