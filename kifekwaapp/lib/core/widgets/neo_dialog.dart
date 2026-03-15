import 'dart:ui';

import 'package:flutter/material.dart';

import '../theme/app_colors.dart';
import '../theme/app_theme.dart';
import '../theme/neo_brutal_theme.dart';

/// Widget NeoDialog - Dialog modal néo-brutaliste centré.
///
/// Caractéristiques :
/// - Overlay semi-transparent flouté
/// - Carte centrée avec style néo-brutaliste (bordure + ombre décalée)
/// - Animation scale + fade à l'entrée/sortie
/// - Support pour titre, contenu et actions
///
/// Ce widget est généralement utilisé via [showNeoDialog].
///
/// Exemple d'utilisation directe :
/// ```dart
/// NeoDialog(
///   title: 'Confirmation',
///   content: Text('Êtes-vous sûr de vouloir continuer ?'),
///   actions: [
///     NeoButton(label: 'Annuler', onTap: () => Navigator.pop(context)),
///     NeoButton(label: 'Confirmer', color: AppColors.success, onTap: () {}),
///   ],
/// )
/// ```
class NeoDialog extends StatelessWidget {
  const NeoDialog({
    super.key,
    this.title,
    this.content,
    this.actions,
    this.backgroundColor,
    this.titleStyle,
    this.contentPadding,
    this.actionsPadding,
    this.actionsAlignment = MainAxisAlignment.end,
    this.actionsSpacing = NeoBrutalTheme.paddingS,
  });

  /// Titre du dialog (optionnel)
  final String? title;

  /// Contenu principal du dialog
  final Widget? content;

  /// Boutons d'action en bas du dialog
  final List<Widget>? actions;

  /// Couleur de fond (défaut: AppColors.cream)
  final Color? backgroundColor;

  /// Style du titre (défaut: Syne 20px bold)
  final TextStyle? titleStyle;

  /// Padding du contenu (défaut: 16px horizontal)
  final EdgeInsetsGeometry? contentPadding;

  /// Padding des actions (défaut: 16px)
  final EdgeInsetsGeometry? actionsPadding;

  /// Alignement des actions (défaut: end)
  final MainAxisAlignment actionsAlignment;

  /// Espacement entre les actions (défaut: 8px)
  final double actionsSpacing;

  @override
  Widget build(BuildContext context) {
    final effectiveBackgroundColor = backgroundColor ?? AppColors.cream;
    final effectiveTitleStyle = titleStyle ??
        AppTheme.headingSmall.copyWith(
          color: AppColors.border,
        );
    final effectiveContentPadding = contentPadding ??
        const EdgeInsets.symmetric(
          horizontal: NeoBrutalTheme.paddingL,
        );
    final effectiveActionsPadding = actionsPadding ??
        const EdgeInsets.all(NeoBrutalTheme.paddingL);

    return Container(
      constraints: BoxConstraints(
        maxWidth: MediaQuery.of(context).size.width * 0.85,
        minWidth: 280,
      ),
      decoration: BoxDecoration(
        color: effectiveBackgroundColor,
        borderRadius: BorderRadius.circular(NeoBrutalTheme.borderRadiusMedium),
        border: Border.all(
          color: AppColors.border,
          width: NeoBrutalTheme.borderWidth,
        ),
        boxShadow: NeoBrutalTheme.boxShadowLarge,
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          // Titre
          if (title != null) ...[
            Padding(
              padding: const EdgeInsets.only(
                left: NeoBrutalTheme.paddingL,
                right: NeoBrutalTheme.paddingL,
                top: NeoBrutalTheme.paddingL,
                bottom: NeoBrutalTheme.paddingS,
              ),
              child: Text(
                title!,
                style: effectiveTitleStyle,
                textAlign: TextAlign.center,
              ),
            ),
          ],
          // Contenu
          if (content != null) ...[
            Flexible(
              child: SingleChildScrollView(
                padding: effectiveContentPadding,
                child: content,
              ),
            ),
          ],
          // Actions
          if (actions != null && actions!.isNotEmpty) ...[
            Padding(
              padding: effectiveActionsPadding,
              child: _buildActions(),
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildActions() {
    if (actions == null || actions!.isEmpty) {
      return const SizedBox.shrink();
    }

    // Si une seule action, on la met en pleine largeur
    if (actions!.length == 1) {
      return actions!.first;
    }

    // Plusieurs actions : on les wrap dans une Row ou Wrap selon l'espace
    return Wrap(
      alignment: WrapAlignment.end,
      spacing: actionsSpacing,
      runSpacing: actionsSpacing,
      children: actions!,
    );
  }
}

/// Affiche un dialog néo-brutaliste avec overlay flouté et animation.
///
/// Exemple d'utilisation :
/// ```dart
/// final result = await showNeoDialog<bool>(
///   context: context,
///   builder: (context) => NeoDialog(
///     title: 'Supprimer ?',
///     content: Text('Cette action est irréversible.'),
///     actions: [
///       NeoButton(
///         label: 'Annuler',
///         onTap: () => Navigator.pop(context, false),
///       ),
///       NeoButton(
///         label: 'Supprimer',
///         color: AppColors.error,
///         onTap: () => Navigator.pop(context, true),
///       ),
///     ],
///   ),
/// );
/// ```
Future<T?> showNeoDialog<T>({
  required BuildContext context,
  required WidgetBuilder builder,
  bool barrierDismissible = true,
  RouteSettings? routeSettings,
}) {
  return showGeneralDialog<T>(
    context: context,
    barrierDismissible: barrierDismissible,
    barrierLabel: MaterialLocalizations.of(context).modalBarrierDismissLabel,
    barrierColor: Colors.transparent,
    transitionDuration: NeoBrutalTheme.animationDurationSlow,
    routeSettings: routeSettings,
    pageBuilder: (context, animation, secondaryAnimation) {
      return _NeoDialogWrapper(
        barrierDismissible: barrierDismissible,
        child: builder(context),
      );
    },
    transitionBuilder: (context, animation, secondaryAnimation, child) {
      return FadeTransition(
        opacity: CurvedAnimation(
          parent: animation,
          curve: NeoBrutalTheme.animationCurve,
        ),
        child: ScaleTransition(
          scale: Tween<double>(begin: 0.9, end: 1.0).animate(
            CurvedAnimation(
              parent: animation,
              curve: NeoBrutalTheme.animationCurve,
            ),
          ),
          child: child,
        ),
      );
    },
  );
}

/// Wrapper interne qui gère l'overlay flouté.
class _NeoDialogWrapper extends StatelessWidget {
  const _NeoDialogWrapper({
    required this.child,
    required this.barrierDismissible,
  });

  final Widget child;
  final bool barrierDismissible;

  @override
  Widget build(BuildContext context) {
    return Stack(
      children: [
        // Overlay flouté avec tap-to-dismiss
        Positioned.fill(
          child: GestureDetector(
            onTap: barrierDismissible ? () => Navigator.pop(context) : null,
            child: BackdropFilter(
              filter: ImageFilter.blur(sigmaX: 5.0, sigmaY: 5.0),
              child: Container(
                color: Colors.black.withValues(alpha: 0.3),
              ),
            ),
          ),
        ),
        // Dialog centré
        Center(
          child: Material(
            type: MaterialType.transparency,
            child: child,
          ),
        ),
      ],
    );
  }
}

/// Affiche un dialog de confirmation néo-brutaliste.
///
/// Raccourci pratique pour les confirmations simples oui/non.
///
/// Exemple d'utilisation :
/// ```dart
/// final confirmed = await showNeoConfirmDialog(
///   context: context,
///   title: 'Supprimer l\'événement ?',
///   message: 'Cette action est irréversible.',
///   confirmLabel: 'Supprimer',
///   confirmColor: AppColors.error,
/// );
///
/// if (confirmed == true) {
///   // Effectuer la suppression
/// }
/// ```
Future<bool?> showNeoConfirmDialog({
  required BuildContext context,
  required String title,
  String? message,
  String confirmLabel = 'Confirmer',
  String cancelLabel = 'Annuler',
  Color? confirmColor,
  Color? cancelColor,
  bool barrierDismissible = true,
}) {
  return showNeoDialog<bool>(
    context: context,
    barrierDismissible: barrierDismissible,
    builder: (context) => NeoDialog(
      title: title,
      content: message != null
          ? Padding(
              padding: const EdgeInsets.only(bottom: NeoBrutalTheme.paddingS),
              child: Text(
                message,
                style: AppTheme.bodyMedium.copyWith(
                  color: AppColors.border.withValues(alpha: 0.8),
                ),
                textAlign: TextAlign.center,
              ),
            )
          : null,
      actions: [
        _NeoDialogButton(
          label: cancelLabel,
          color: cancelColor ?? AppColors.white,
          onTap: () => Navigator.pop(context, false),
        ),
        _NeoDialogButton(
          label: confirmLabel,
          color: confirmColor ?? AppColors.success,
          onTap: () => Navigator.pop(context, true),
        ),
      ],
    ),
  );
}

/// Affiche un dialog d'alerte néo-brutaliste.
///
/// Raccourci pratique pour les messages d'information avec un seul bouton.
///
/// Exemple d'utilisation :
/// ```dart
/// await showNeoAlertDialog(
///   context: context,
///   title: 'Erreur',
///   message: 'Une erreur est survenue. Veuillez réessayer.',
///   buttonLabel: 'OK',
///   buttonColor: AppColors.error,
/// );
/// ```
Future<void> showNeoAlertDialog({
  required BuildContext context,
  required String title,
  String? message,
  String buttonLabel = 'OK',
  Color? buttonColor,
  bool barrierDismissible = true,
}) {
  return showNeoDialog<void>(
    context: context,
    barrierDismissible: barrierDismissible,
    builder: (context) => NeoDialog(
      title: title,
      content: message != null
          ? Padding(
              padding: const EdgeInsets.only(bottom: NeoBrutalTheme.paddingS),
              child: Text(
                message,
                style: AppTheme.bodyMedium.copyWith(
                  color: AppColors.border.withValues(alpha: 0.8),
                ),
                textAlign: TextAlign.center,
              ),
            )
          : null,
      actions: [
        _NeoDialogButton(
          label: buttonLabel,
          color: buttonColor ?? AppColors.skyBlue,
          onTap: () => Navigator.pop(context),
          fullWidth: true,
        ),
      ],
    ),
  );
}

/// Bouton interne pour les dialogs.
/// Utilise le style NeoButton mais en version simplifiée pour éviter les dépendances circulaires.
class _NeoDialogButton extends StatefulWidget {
  const _NeoDialogButton({
    required this.label,
    required this.onTap,
    this.color,
    this.fullWidth = false,
  });

  final String label;
  final VoidCallback onTap;
  final Color? color;
  final bool fullWidth;

  @override
  State<_NeoDialogButton> createState() => _NeoDialogButtonState();
}

class _NeoDialogButtonState extends State<_NeoDialogButton> {
  bool _isPressed = false;

  @override
  Widget build(BuildContext context) {
    final effectiveColor = widget.color ?? AppColors.white;
    final shadowOffset = _isPressed
        ? NeoBrutalTheme.shadowOffsetPressed
        : NeoBrutalTheme.shadowOffsetSmall;
    final translation = _isPressed
        ? Offset(
            NeoBrutalTheme.shadowOffsetSmall.dx -
                NeoBrutalTheme.shadowOffsetPressed.dx,
            NeoBrutalTheme.shadowOffsetSmall.dy -
                NeoBrutalTheme.shadowOffsetPressed.dy,
          )
        : Offset.zero;

    Widget button = GestureDetector(
      onTapDown: (_) => setState(() => _isPressed = true),
      onTapUp: (_) => setState(() => _isPressed = false),
      onTapCancel: () => setState(() => _isPressed = false),
      onTap: widget.onTap,
      child: AnimatedContainer(
        duration: NeoBrutalTheme.animationDurationFast,
        curve: NeoBrutalTheme.animationCurve,
        transform: Matrix4.translationValues(translation.dx, translation.dy, 0),
        padding: const EdgeInsets.symmetric(
          horizontal: NeoBrutalTheme.paddingL,
          vertical: NeoBrutalTheme.paddingM,
        ),
        decoration: BoxDecoration(
          color: effectiveColor,
          borderRadius: BorderRadius.circular(NeoBrutalTheme.borderRadiusSmall),
          border: Border.all(
            color: AppColors.border,
            width: NeoBrutalTheme.borderWidthThin,
          ),
          boxShadow: [
            BoxShadow(
              color: AppColors.shadow,
              offset: shadowOffset,
              blurRadius: 0,
              spreadRadius: 0,
            ),
          ],
        ),
        child: Text(
          widget.label,
          style: AppTheme.buttonMedium.copyWith(
            color: AppColors.border,
          ),
          textAlign: TextAlign.center,
        ),
      ),
    );

    if (widget.fullWidth) {
      button = SizedBox(
        width: double.infinity,
        child: button,
      );
    }

    return button;
  }
}
