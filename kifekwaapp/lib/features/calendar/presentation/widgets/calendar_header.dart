import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:intl/intl.dart';

import '../../../../core/theme/app_colors.dart';
import '../../../../core/theme/neo_brutal_theme.dart';
import '../../../../core/widgets/neo_button.dart';
import '../../../../core/widgets/neo_toggle.dart';
import '../../domain/calendar_view_mode.dart';

/// Header du calendrier avec navigation temporelle et toggle de vue.
///
/// Affiche:
/// - Le mois en Syne 28px et l'annee en Space Mono
/// - Boutons de navigation: precedent, aujourd'hui, suivant
/// - Toggle pour le mode de vue (Semaine/Mois/Liste)
class CalendarHeader extends StatelessWidget {
  const CalendarHeader({
    super.key,
    required this.focusedDate,
    required this.viewMode,
    this.onPrevious,
    this.onNext,
    this.onToday,
    this.onViewModeChanged,
    this.onDateSelected,
  });

  /// Date actuellement affichee (determine le mois/annee affiches)
  final DateTime focusedDate;

  /// Mode de vue actuel
  final CalendarViewMode viewMode;

  /// Callback pour naviguer au mois precedent
  final VoidCallback? onPrevious;

  /// Callback pour naviguer au mois suivant
  final VoidCallback? onNext;

  /// Callback pour revenir a aujourd'hui
  final VoidCallback? onToday;

  /// Callback quand le mode de vue change
  final ValueChanged<CalendarViewMode>? onViewModeChanged;

  /// Callback quand une date est selectionnee via le picker
  final ValueChanged<DateTime>? onDateSelected;

  void _showMonthYearPicker(BuildContext context) {
    showModalBottomSheet<DateTime>(
      context: context,
      backgroundColor: AppColors.cream,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(
          top: Radius.circular(NeoBrutalTheme.borderRadiusLarge),
        ),
        side: BorderSide(
          color: AppColors.border,
          width: NeoBrutalTheme.borderWidthThick,
        ),
      ),
      builder: (context) => _MonthYearPicker(
        initialDate: focusedDate,
        onDateSelected: (date) {
          Navigator.of(context).pop();
          onDateSelected?.call(date);
        },
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    // Format du mois abrege en francais avec majuscule (Janv., Fevr., etc.)
    final monthFormat = DateFormat.MMM('fr_FR');
    final month = monthFormat.format(focusedDate);
    final capitalizedMonth = month[0].toUpperCase() + month.substring(1);
    final year = focusedDate.year.toString();

    return Padding(
      padding: const EdgeInsets.symmetric(
        horizontal: NeoBrutalTheme.paddingL,
        vertical: NeoBrutalTheme.paddingM,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Ligne superieure: Titre + Navigation
          Row(
            children: [
              // Titre: Mois + Annee (cliquable pour ouvrir le picker)
              Expanded(
                child: GestureDetector(
                  onTap: () => _showMonthYearPicker(context),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      // Mois en Syne 28px
                      Text(
                        capitalizedMonth,
                        style: GoogleFonts.syne(
                          fontSize: 28,
                          fontWeight: FontWeight.w700,
                          color: AppColors.border,
                        ),
                      ),
                      // Annee en Space Mono
                      Text(
                        year,
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                    ],
                  ),
                ),
              ),
              // Boutons de navigation
              Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  // Bouton precedent
                  _NavIconButton(
                    icon: Icons.chevron_left,
                    onPressed: onPrevious,
                  ),
                  const SizedBox(width: NeoBrutalTheme.paddingS),
                  // Bouton aujourd'hui
                  NeoButton(
                    label: "Aujourd'hui",
                    size: NeoButtonSize.small,
                    color: AppColors.peach,
                    onPressed: onToday,
                  ),
                  const SizedBox(width: NeoBrutalTheme.paddingS),
                  // Bouton suivant
                  _NavIconButton(
                    icon: Icons.chevron_right,
                    onPressed: onNext,
                  ),
                ],
              ),
            ],
          ),
          const SizedBox(height: NeoBrutalTheme.paddingL),
          // Toggle de vue
          NeoToggle<CalendarViewMode>(
            options: const [
              NeoToggleOption(value: CalendarViewMode.week, label: 'Semaine'),
              NeoToggleOption(value: CalendarViewMode.month, label: 'Mois'),
              NeoToggleOption(value: CalendarViewMode.list, label: 'Liste'),
            ],
            selectedValue: viewMode,
            onChanged: onViewModeChanged,
          ),
        ],
      ),
    );
  }
}

/// Bouton icone de navigation avec animation push neo-brutaliste.
class _NavIconButton extends StatefulWidget {
  const _NavIconButton({
    required this.icon,
    this.onPressed,
  });

  final IconData icon;
  final VoidCallback? onPressed;

  @override
  State<_NavIconButton> createState() => _NavIconButtonState();
}

class _NavIconButtonState extends State<_NavIconButton> {
  bool _isPressed = false;

  bool get _isClickable => widget.onPressed != null;

  /// Offset d'ombre selon l'etat
  Offset get _shadowOffset {
    if (_isPressed) return NeoBrutalTheme.shadowOffsetPressed;
    return NeoBrutalTheme.shadowOffset;
  }

  /// Translation quand presse
  Offset get _pressedTranslation {
    if (!_isPressed) return Offset.zero;
    return Offset(
      NeoBrutalTheme.shadowOffset.dx - NeoBrutalTheme.shadowOffsetPressed.dx,
      NeoBrutalTheme.shadowOffset.dy - NeoBrutalTheme.shadowOffsetPressed.dy,
    );
  }

  void _handleTapDown(TapDownDetails details) {
    if (!_isClickable) return;
    setState(() => _isPressed = true);
  }

  void _handleTapUp(TapUpDetails details) {
    if (!_isClickable) return;
    setState(() => _isPressed = false);
  }

  void _handleTapCancel() {
    if (!_isClickable) return;
    setState(() => _isPressed = false);
  }

  @override
  Widget build(BuildContext context) {
    final boxShadow = [
      BoxShadow(
        color: AppColors.shadow,
        offset: _shadowOffset,
        blurRadius: 0,
        spreadRadius: 0,
      ),
    ];

    Widget buttonContent = AnimatedContainer(
      duration: NeoBrutalTheme.animationDurationFast,
      curve: NeoBrutalTheme.animationCurve,
      width: 36,
      height: 36,
      decoration: BoxDecoration(
        color: AppColors.white,
        borderRadius: BorderRadius.circular(NeoBrutalTheme.borderRadiusSmall),
        border: Border.all(
          color: AppColors.border,
          width: NeoBrutalTheme.borderWidthThin,
        ),
        boxShadow: boxShadow,
      ),
      transform: Matrix4.translationValues(
        _pressedTranslation.dx,
        _pressedTranslation.dy,
        0,
      ),
      child: Center(
        child: Icon(
          widget.icon,
          color: AppColors.border,
          size: 20,
        ),
      ),
    );

    if (_isClickable) {
      buttonContent = GestureDetector(
        onTapDown: _handleTapDown,
        onTapUp: _handleTapUp,
        onTapCancel: _handleTapCancel,
        onTap: widget.onPressed,
        child: buttonContent,
      );
    } else {
      buttonContent = Opacity(
        opacity: 0.5,
        child: buttonContent,
      );
    }

    return buttonContent;
  }
}

/// Picker modal pour selectionner le mois et l'annee.
class _MonthYearPicker extends StatefulWidget {
  const _MonthYearPicker({
    required this.initialDate,
    required this.onDateSelected,
  });

  final DateTime initialDate;
  final ValueChanged<DateTime> onDateSelected;

  @override
  State<_MonthYearPicker> createState() => _MonthYearPickerState();
}

class _MonthYearPickerState extends State<_MonthYearPicker> {
  late int _selectedMonth;
  late int _selectedYear;
  late ScrollController _yearScrollController;

  // Mois abreges en francais
  static const List<String> _months = [
    'Janv.',
    'Fevr.',
    'Mars',
    'Avr.',
    'Mai',
    'Juin',
    'Juil.',
    'Aout',
    'Sept.',
    'Oct.',
    'Nov.',
    'Dec.',
  ];

  // Largeur d'un chip annee + spacing
  static const double _yearChipWidth = 72.0;
  static const double _yearSpacing = NeoBrutalTheme.paddingS;

  @override
  void initState() {
    super.initState();
    _selectedMonth = widget.initialDate.month;
    _selectedYear = widget.initialDate.year;
    _yearScrollController = ScrollController();

    // Scroll vers l'annee selectionnee apres le build
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _scrollToSelectedYear();
    });
  }

  @override
  void dispose() {
    _yearScrollController.dispose();
    super.dispose();
  }

  void _scrollToSelectedYear() {
    final currentYear = DateTime.now().year;
    final selectedIndex = _selectedYear - (currentYear - 10);
    if (selectedIndex >= 0 && selectedIndex < 21) {
      final offset = selectedIndex * (_yearChipWidth + _yearSpacing) -
          (MediaQuery.of(context).size.width / 2) +
          (_yearChipWidth / 2);
      _yearScrollController.animateTo(
        offset.clamp(0.0, _yearScrollController.position.maxScrollExtent),
        duration: NeoBrutalTheme.animationDuration,
        curve: NeoBrutalTheme.animationCurve,
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final currentYear = DateTime.now().year;
    final years = List.generate(21, (index) => currentYear - 10 + index);

    return SingleChildScrollView(
      child: Padding(
        padding: const EdgeInsets.all(NeoBrutalTheme.paddingL),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Poignee
            Center(
              child: Container(
                width: 40,
                height: 4,
                decoration: BoxDecoration(
                  color: AppColors.border.withValues(alpha: 0.3),
                  borderRadius: BorderRadius.circular(2),
                ),
              ),
            ),
            const SizedBox(height: NeoBrutalTheme.paddingL),
            // Titre
            Text(
              'Selectionner une date',
              style: GoogleFonts.syne(
                fontSize: 20,
                fontWeight: FontWeight.w700,
                color: AppColors.border,
              ),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: NeoBrutalTheme.paddingXL),
            // Selection de l'annee
            Text(
              'Annee',
              style: Theme.of(context).textTheme.labelLarge,
            ),
            const SizedBox(height: NeoBrutalTheme.paddingS),
            SizedBox(
              height: 48,
              child: ListView.separated(
                controller: _yearScrollController,
                scrollDirection: Axis.horizontal,
                itemCount: years.length,
                separatorBuilder: (_, _) =>
                    const SizedBox(width: NeoBrutalTheme.paddingS),
                itemBuilder: (context, index) {
                  final year = years[index];
                  final isSelected = year == _selectedYear;
                  return SizedBox(
                    width: _yearChipWidth,
                    child: _YearChip(
                      year: year,
                      isSelected: isSelected,
                      onTap: () => setState(() => _selectedYear = year),
                    ),
                  );
                },
              ),
            ),
            const SizedBox(height: NeoBrutalTheme.paddingL),
            // Selection du mois
            Text(
              'Mois',
              style: Theme.of(context).textTheme.labelLarge,
            ),
            const SizedBox(height: NeoBrutalTheme.paddingS),
            GridView.builder(
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                crossAxisCount: 4,
                mainAxisSpacing: NeoBrutalTheme.paddingS,
                crossAxisSpacing: NeoBrutalTheme.paddingS,
                childAspectRatio: 2.0,
              ),
              itemCount: 12,
              itemBuilder: (context, index) {
                final month = index + 1;
                final isSelected = month == _selectedMonth;
                return _MonthChip(
                  label: _months[index],
                  isSelected: isSelected,
                  onTap: () => setState(() => _selectedMonth = month),
                );
              },
            ),
            const SizedBox(height: NeoBrutalTheme.paddingL),
            // Bouton de confirmation
            NeoButton(
              label: 'Confirmer',
              color: AppColors.peach,
              fullWidth: true,
              onPressed: () {
                widget.onDateSelected(DateTime(_selectedYear, _selectedMonth, 1));
              },
            ),
            const SizedBox(height: NeoBrutalTheme.paddingM),
          ],
        ),
      ),
    );
  }
}

/// Chip pour la selection de l'annee.
class _YearChip extends StatelessWidget {
  const _YearChip({
    required this.year,
    required this.isSelected,
    required this.onTap,
  });

  final int year;
  final bool isSelected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: AnimatedContainer(
        duration: NeoBrutalTheme.animationDurationFast,
        decoration: BoxDecoration(
          color: isSelected ? AppColors.pink : AppColors.white,
          borderRadius: BorderRadius.circular(NeoBrutalTheme.borderRadiusSmall),
          border: Border.all(
            color: AppColors.border,
            width: NeoBrutalTheme.borderWidthThin,
          ),
          boxShadow: isSelected ? null : NeoBrutalTheme.boxShadowSmall,
        ),
        child: Center(
          child: Text(
            year.toString(),
            style: TextStyle(
              fontSize: 14,
              fontWeight: isSelected ? FontWeight.w700 : FontWeight.w500,
              color: AppColors.border,
            ),
          ),
        ),
      ),
    );
  }
}

/// Chip pour la selection du mois.
class _MonthChip extends StatelessWidget {
  const _MonthChip({
    required this.label,
    required this.isSelected,
    required this.onTap,
  });

  final String label;
  final bool isSelected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: AnimatedContainer(
        duration: NeoBrutalTheme.animationDurationFast,
        decoration: BoxDecoration(
          color: isSelected ? AppColors.pink : AppColors.white,
          borderRadius: BorderRadius.circular(NeoBrutalTheme.borderRadiusSmall),
          border: Border.all(
            color: AppColors.border,
            width: NeoBrutalTheme.borderWidthThin,
          ),
          boxShadow: isSelected ? null : NeoBrutalTheme.boxShadowSmall,
        ),
        child: Center(
          child: Text(
            label,
            style: TextStyle(
              fontSize: 13,
              fontWeight: isSelected ? FontWeight.w700 : FontWeight.w500,
              color: AppColors.border,
            ),
          ),
        ),
      ),
    );
  }
}
