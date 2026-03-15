import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:google_fonts/google_fonts.dart';

import '../theme/app_colors.dart';
import '../theme/neo_brutal_theme.dart';

/// Widget NeoInput - Champ de saisie néo-brutaliste.
///
/// Caractéristiques :
/// - Bordure 2px standard, 2.5px au focus
/// - Border-radius 8px
/// - Ombre 3px au focus
/// - Label Space Mono bold au-dessus du champ
/// - Support obscureText pour les mots de passe
/// - Support suffixIcon pour toggle visibility
///
/// Exemple d'utilisation :
/// ```dart
/// NeoInput(
///   label: 'Pseudo',
///   controller: _usernameController,
///   prefixIcon: Icons.person_outline,
/// )
///
/// NeoInput(
///   label: 'Mot de passe',
///   controller: _passwordController,
///   obscureText: true,
///   prefixIcon: Icons.lock_outline,
/// )
/// ```
class NeoInput extends StatefulWidget {
  const NeoInput({
    super.key,
    required this.label,
    this.controller,
    this.focusNode,
    this.obscureText = false,
    this.prefixIcon,
    this.suffixIcon,
    this.onSuffixTap,
    this.hintText,
    this.errorText,
    this.enabled = true,
    this.autofocus = false,
    this.keyboardType,
    this.textInputAction,
    this.onSubmitted,
    this.onChanged,
    this.inputFormatters,
  });

  /// Label affiché au-dessus du champ
  final String label;

  /// Controller pour le TextField
  final TextEditingController? controller;

  /// FocusNode pour contrôler le focus
  final FocusNode? focusNode;

  /// Si true, masque le texte (pour les mots de passe)
  final bool obscureText;

  /// Icône affichée à gauche du champ
  final IconData? prefixIcon;

  /// Icône affichée à droite du champ (ex: toggle visibility)
  final IconData? suffixIcon;

  /// Callback au tap sur l'icône suffix
  final VoidCallback? onSuffixTap;

  /// Texte de suggestion (placeholder)
  final String? hintText;

  /// Message d'erreur (si présent, affiche en rouge)
  final String? errorText;

  /// Si false, le champ est désactivé
  final bool enabled;

  /// Si true, focus automatique au mount
  final bool autofocus;

  /// Type de clavier
  final TextInputType? keyboardType;

  /// Action du clavier (next, done, etc.)
  final TextInputAction? textInputAction;

  /// Callback quand l'utilisateur soumet (ex: appui sur Entrée)
  final ValueChanged<String>? onSubmitted;

  /// Callback à chaque changement de texte
  final ValueChanged<String>? onChanged;

  /// Formatters pour valider/transformer l'input
  final List<TextInputFormatter>? inputFormatters;

  @override
  State<NeoInput> createState() => _NeoInputState();
}

class _NeoInputState extends State<NeoInput> {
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
              color: _hasError
                  ? AppColors.error
                  : AppColors.border,
            ),
          ),
        ),

        // Input container avec animation
        AnimatedContainer(
          duration: NeoBrutalTheme.animationDurationFast,
          curve: NeoBrutalTheme.animationCurve,
          decoration: BoxDecoration(
            color: widget.enabled ? AppColors.white : AppColors.white.withValues(alpha: 0.5),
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
            obscureText: widget.obscureText,
            enabled: widget.enabled,
            autofocus: widget.autofocus,
            keyboardType: widget.keyboardType,
            textInputAction: widget.textInputAction,
            onSubmitted: widget.onSubmitted,
            onChanged: widget.onChanged,
            inputFormatters: widget.inputFormatters,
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
              prefixIcon: widget.prefixIcon != null
                  ? Icon(
                      widget.prefixIcon,
                      color: _hasFocus
                          ? AppColors.hotPink
                          : AppColors.border.withValues(alpha: 0.7),
                      size: 20,
                    )
                  : null,
              suffixIcon: widget.suffixIcon != null
                  ? GestureDetector(
                      onTap: widget.onSuffixTap,
                      child: Icon(
                        widget.suffixIcon,
                        color: AppColors.border.withValues(alpha: 0.7),
                        size: 20,
                      ),
                    )
                  : null,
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
