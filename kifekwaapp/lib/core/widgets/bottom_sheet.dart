import 'dart:ui';

import 'package:flutter/material.dart';

import '../theme/app_colors.dart';
import '../theme/neo_brutal_theme.dart';

/// Border radius pour le top du bottom sheet (20px selon CDC)
const double _kBottomSheetTopRadius = 20.0;

/// Taille du handle central
const double _kHandleWidth = 40.0;
const double _kHandleHeight = 4.0;

/// Widget NeoBottomSheet - Panneau modal néo-brutaliste depuis le bas.
///
/// Caractéristiques :
/// - Overlay semi-transparent flouté
/// - Panel glissant depuis le bas
/// - Handle central de 40×4px
/// - Fond cream avec border-radius top 20px
/// - Bordure épaisse noire en haut
/// - Support du drag-to-dismiss
///
/// Ce widget est généralement utilisé via [showNeoBottomSheet].
class NeoBottomSheet extends StatelessWidget {
  const NeoBottomSheet({
    super.key,
    required this.child,
    this.maxHeight,
    this.showHandle = true,
    this.backgroundColor,
    this.padding,
  });

  /// Contenu du bottom sheet
  final Widget child;

  /// Hauteur maximale (défaut: 90% de l'écran)
  final double? maxHeight;

  /// Afficher le handle central (défaut: true)
  final bool showHandle;

  /// Couleur de fond (défaut: AppColors.cream)
  final Color? backgroundColor;

  /// Padding intérieur (défaut: 16px horizontal, 8px top, 16px bottom)
  final EdgeInsetsGeometry? padding;

  @override
  Widget build(BuildContext context) {
    final effectiveBackgroundColor = backgroundColor ?? AppColors.cream;
    final effectivePadding = padding ??
        const EdgeInsets.only(
          left: NeoBrutalTheme.paddingL,
          right: NeoBrutalTheme.paddingL,
          top: NeoBrutalTheme.paddingS,
          bottom: NeoBrutalTheme.paddingL,
        );

    return Container(
      constraints: BoxConstraints(
        maxHeight:
            maxHeight ?? MediaQuery.of(context).size.height * 0.9,
      ),
      decoration: BoxDecoration(
        color: effectiveBackgroundColor,
        borderRadius: const BorderRadius.only(
          topLeft: Radius.circular(_kBottomSheetTopRadius),
          topRight: Radius.circular(_kBottomSheetTopRadius),
        ),
        border: Border(
          top: BorderSide(
            color: AppColors.border,
            width: NeoBrutalTheme.borderWidthThick,
          ),
          left: BorderSide(
            color: AppColors.border,
            width: NeoBrutalTheme.borderWidthThick,
          ),
          right: BorderSide(
            color: AppColors.border,
            width: NeoBrutalTheme.borderWidthThick,
          ),
        ),
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          // Handle
          if (showHandle) ...[
            const SizedBox(height: NeoBrutalTheme.paddingM),
            _buildHandle(),
            const SizedBox(height: NeoBrutalTheme.paddingS),
          ],
          // Contenu
          Flexible(
            child: Padding(
              padding: effectivePadding,
              child: child,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildHandle() {
    return Container(
      width: _kHandleWidth,
      height: _kHandleHeight,
      decoration: BoxDecoration(
        color: AppColors.border,
        borderRadius: BorderRadius.circular(NeoBrutalTheme.borderRadiusPill),
      ),
    );
  }
}

/// Affiche un bottom sheet néo-brutaliste avec overlay flouté.
///
/// Exemple d'utilisation :
/// ```dart
/// await showNeoBottomSheet(
///   context: context,
///   builder: (context) => Column(
///     mainAxisSize: MainAxisSize.min,
///     children: [
///       Text('Contenu du bottom sheet'),
///       NeoButton(
///         label: 'Fermer',
///         onTap: () => Navigator.pop(context),
///       ),
///     ],
///   ),
/// );
/// ```
Future<T?> showNeoBottomSheet<T>({
  required BuildContext context,
  required WidgetBuilder builder,
  bool isDismissible = true,
  bool enableDrag = true,
  double? maxHeight,
  bool showHandle = true,
  Color? backgroundColor,
  EdgeInsetsGeometry? padding,
}) {
  return showModalBottomSheet<T>(
    context: context,
    isDismissible: isDismissible,
    enableDrag: enableDrag,
    isScrollControlled: true,
    backgroundColor: Colors.transparent,
    barrierColor: Colors.transparent,
    useSafeArea: false,
    constraints: const BoxConstraints(maxWidth: double.infinity),
    builder: (context) => _NeoBottomSheetWrapper(
      isDismissible: isDismissible,
      child: NeoBottomSheet(
        maxHeight: maxHeight,
        showHandle: showHandle,
        backgroundColor: backgroundColor,
        padding: padding,
        child: builder(context),
      ),
    ),
  );
}

/// Wrapper interne qui gère l'overlay flouté et l'animation.
class _NeoBottomSheetWrapper extends StatelessWidget {
  const _NeoBottomSheetWrapper({
    required this.child,
    required this.isDismissible,
  });

  final Widget child;
  final bool isDismissible;

  @override
  Widget build(BuildContext context) {
    final screenSize = MediaQuery.of(context).size;

    return SizedBox(
      width: screenSize.width,
      height: screenSize.height,
      child: Stack(
        children: [
          // Overlay flouté avec tap-to-dismiss
          Positioned.fill(
            child: GestureDetector(
              onTap: isDismissible ? () => Navigator.pop(context) : null,
              child: BackdropFilter(
                filter: ImageFilter.blur(sigmaX: 5.0, sigmaY: 5.0),
                child: Container(
                  color: Colors.transparent,
                ),
              ),
            ),
          ),
          // Bottom sheet positionné en bas
          Positioned(
            left: 0,
            right: 0,
            bottom: 0,
            child: child,
          ),
        ],
      ),
    );
  }
}

/// Affiche un bottom sheet néo-brutaliste scrollable.
///
/// Utilisez cette variante quand le contenu peut dépasser la hauteur
/// maximale et nécessite un défilement.
///
/// Exemple d'utilisation :
/// ```dart
/// await showNeoScrollableBottomSheet(
///   context: context,
///   builder: (context, scrollController) => ListView.builder(
///     controller: scrollController,
///     itemCount: 50,
///     itemBuilder: (context, index) => ListTile(title: Text('Item $index')),
///   ),
/// );
/// ```
Future<T?> showNeoScrollableBottomSheet<T>({
  required BuildContext context,
  required Widget Function(BuildContext context, ScrollController scrollController) builder,
  bool isDismissible = true,
  bool enableDrag = true,
  double initialChildSize = 0.5,
  double minChildSize = 0.25,
  double maxChildSize = 0.9,
  bool showHandle = true,
  Color? backgroundColor,
}) {
  return showModalBottomSheet<T>(
    context: context,
    isDismissible: isDismissible,
    enableDrag: enableDrag,
    isScrollControlled: true,
    backgroundColor: Colors.transparent,
    barrierColor: Colors.transparent,
    useSafeArea: false,
    constraints: const BoxConstraints(maxWidth: double.infinity),
    builder: (context) => _NeoScrollableBottomSheetWrapper(
      isDismissible: isDismissible,
      initialChildSize: initialChildSize,
      minChildSize: minChildSize,
      maxChildSize: maxChildSize,
      showHandle: showHandle,
      backgroundColor: backgroundColor,
      builder: builder,
    ),
  );
}

/// Wrapper interne pour le bottom sheet scrollable.
class _NeoScrollableBottomSheetWrapper extends StatelessWidget {
  const _NeoScrollableBottomSheetWrapper({
    required this.builder,
    required this.isDismissible,
    required this.initialChildSize,
    required this.minChildSize,
    required this.maxChildSize,
    required this.showHandle,
    this.backgroundColor,
  });

  final Widget Function(BuildContext context, ScrollController scrollController) builder;
  final bool isDismissible;
  final double initialChildSize;
  final double minChildSize;
  final double maxChildSize;
  final bool showHandle;
  final Color? backgroundColor;

  @override
  Widget build(BuildContext context) {
    final effectiveBackgroundColor = backgroundColor ?? AppColors.cream;
    final screenSize = MediaQuery.of(context).size;

    return SizedBox(
      width: screenSize.width,
      height: screenSize.height,
      child: Stack(
        children: [
          // Overlay flouté avec tap-to-dismiss
          Positioned.fill(
            child: GestureDetector(
              onTap: isDismissible ? () => Navigator.pop(context) : null,
              child: BackdropFilter(
                filter: ImageFilter.blur(sigmaX: 5.0, sigmaY: 5.0),
                child: Container(
                  color: Colors.transparent,
                ),
              ),
            ),
          ),
          // DraggableScrollableSheet
          DraggableScrollableSheet(
          initialChildSize: initialChildSize,
          minChildSize: minChildSize,
          maxChildSize: maxChildSize,
          builder: (context, scrollController) {
            return Container(
              decoration: BoxDecoration(
                color: effectiveBackgroundColor,
                borderRadius: const BorderRadius.only(
                  topLeft: Radius.circular(_kBottomSheetTopRadius),
                  topRight: Radius.circular(_kBottomSheetTopRadius),
                ),
                border: Border(
                  top: BorderSide(
                    color: AppColors.border,
                    width: NeoBrutalTheme.borderWidthThick,
                  ),
                  left: BorderSide(
                    color: AppColors.border,
                    width: NeoBrutalTheme.borderWidthThick,
                  ),
                  right: BorderSide(
                    color: AppColors.border,
                    width: NeoBrutalTheme.borderWidthThick,
                  ),
                ),
              ),
              child: Column(
                children: [
                  // Handle
                  if (showHandle) ...[
                    const SizedBox(height: NeoBrutalTheme.paddingM),
                    Container(
                      width: _kHandleWidth,
                      height: _kHandleHeight,
                      decoration: BoxDecoration(
                        color: AppColors.border,
                        borderRadius: BorderRadius.circular(
                          NeoBrutalTheme.borderRadiusPill,
                        ),
                      ),
                    ),
                    const SizedBox(height: NeoBrutalTheme.paddingS),
                  ],
                  // Contenu scrollable
                  Expanded(
                    child: Padding(
                      padding: const EdgeInsets.symmetric(
                        horizontal: NeoBrutalTheme.paddingL,
                      ),
                      child: builder(context, scrollController),
                    ),
                  ),
                ],
              ),
            );
          },
        ),
        ],
      ),
    );
  }
}
