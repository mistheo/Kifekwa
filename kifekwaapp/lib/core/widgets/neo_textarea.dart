import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../theme/app_colors.dart';
import '../theme/neo_brutal_theme.dart';

/// Widget NeoTextarea - Champ de saisie multiligne neo-brutaliste.
///
/// Caracteristiques :
/// - Bordure 2px standard, 2.5px au focus
/// - Border-radius 8px
/// - Ombre 3px au focus
/// - Label Space Mono bold au-dessus du champ
/// - Hauteur configurable (defaut: 100px)
///
/// Exemple d'utilisation :
/// ```dart
/// NeoTextarea(
///   label: 'Description',
///   controller: _descriptionController,
///   hintText: 'Decrivez votre evenement...',
/// )
/// ```
class NeoTextarea extends StatefulWidget {
  const NeoTextarea({
    super.key,
    required this.label,
    this.controller,
    this.focusNode,
    this.hintText,
    this.errorText,
    this.enabled = true,
    this.autofocus = false,
    this.minLines = 3,
    this.maxLines = 5,
    this.onChanged,
  });

  /// Label affiche au-dessus du champ
  final String label;

  /// Controller pour le TextField
  final TextEditingController? controller;

  /// FocusNode pour controler le focus
  final FocusNode? focusNode;

  /// Texte de suggestion (placeholder)
  final String? hintText;

  /// Message d'erreur (si present, affiche en rouge)
  final String? errorText;

  /// Si false, le champ est desactive
  final bool enabled;

  /// Si true, focus automatique au mount
  final bool autofocus;

  /// Nombre minimum de lignes visibles
  final int minLines;

  /// Nombre maximum de lignes avant scroll
  final int maxLines;

  /// Callback a chaque changement de texte
  final ValueChanged<String>? onChanged;

  @override
  State<NeoTextarea> createState() => _NeoTextareaState();
}

class _NeoTextareaState extends State<NeoTextarea> {
  late FocusNode _focusNode;
  bool _hasFocus = false;

  @override
  void initState() {
    super.initState();
    _focusNode = widget.focusNode ?? FocusNode();
    _focusNode.addListener(_onFocusChange);
  }

  @override
  void dispose() {
    if (widget.focusNode == null) {
      _focusNode.dispose();
    } else {
      _focusNode.removeListener(_onFocusChange);
    }
    super.dispose();
  }

  void _onFocusChange() {
    setState(() {
      _hasFocus = _focusNode.hasFocus;
    });
  }

  bool get _hasError => widget.errorText != null && widget.errorText!.isNotEmpty;

  Color get _borderColor {
    if (_hasError) return AppColors.error;
    if (_hasFocus) return AppColors.hotPink;
    return AppColors.border;
  }

  double get _borderWidth {
    if (_hasFocus || _hasError) return NeoBrutalTheme.borderWidth;
    return NeoBrutalTheme.borderWidthThin;
  }

  List<BoxShadow> get _boxShadow {
    if (!widget.enabled) return [];
    if (_hasFocus && !_hasError) {
      return [
        BoxShadow(
          color: AppColors.shadow,
          offset: const Offset(3, 3),
          blurRadius: 0,
          spreadRadius: 0,
        ),
      ];
    }
    return [];
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      mainAxisSize: MainAxisSize.min,
      children: [
        // Label
        Padding(
          padding: const EdgeInsets.only(
            left: 4,
            bottom: NeoBrutalTheme.paddingS,
          ),
          child: Text(
            widget.label,
            style: GoogleFonts.spaceMono(
              fontSize: 13,
              fontWeight: FontWeight.w700,
              color: _hasError ? AppColors.error : AppColors.border,
            ),
          ),
        ),

        // Input container avec animation
        AnimatedContainer(
          duration: NeoBrutalTheme.animationDurationFast,
          curve: NeoBrutalTheme.animationCurve,
          decoration: BoxDecoration(
            color: widget.enabled
                ? AppColors.white
                : AppColors.white.withValues(alpha: 0.5),
            borderRadius: NeoBrutalTheme.radiusSmall,
            border: Border.all(
              color: widget.enabled
                  ? _borderColor
                  : AppColors.border.withValues(alpha: 0.5),
              width: _borderWidth,
            ),
            boxShadow: _boxShadow,
          ),
          // ClipRRect pour que le contenu respecte les coins arrondis
          child: ClipRRect(
            borderRadius: BorderRadius.circular(
              NeoBrutalTheme.borderRadiusSmall - _borderWidth,
            ),
            child: TextField(
              controller: widget.controller,
              focusNode: _focusNode,
              enabled: widget.enabled,
              autofocus: widget.autofocus,
              minLines: widget.minLines,
              maxLines: widget.maxLines,
              keyboardType: TextInputType.multiline,
              onChanged: widget.onChanged,
              style: GoogleFonts.spaceMono(
                fontSize: 14,
                fontWeight: FontWeight.w400,
                color: AppColors.border,
              ),
              decoration: InputDecoration(
                hintText: widget.hintText,
                hintStyle: GoogleFonts.spaceMono(
                  fontSize: 14,
                  fontWeight: FontWeight.w400,
                  color: AppColors.border.withValues(alpha: 0.5),
                ),
                contentPadding: const EdgeInsets.symmetric(
                  horizontal: NeoBrutalTheme.paddingL,
                  vertical: NeoBrutalTheme.paddingM,
                ),
                border: InputBorder.none,
                enabledBorder: InputBorder.none,
                focusedBorder: InputBorder.none,
                errorBorder: InputBorder.none,
                focusedErrorBorder: InputBorder.none,
                disabledBorder: InputBorder.none,
              ),
            ),
          ),
        ),

        // Error message
        if (_hasError)
          Padding(
            padding: const EdgeInsets.only(
              left: 4,
              top: NeoBrutalTheme.paddingXS,
            ),
            child: Text(
              widget.errorText!,
              style: GoogleFonts.spaceMono(
                fontSize: 12,
                fontWeight: FontWeight.w400,
                color: AppColors.error,
              ),
            ),
          ),
      ],
    );
  }
}
