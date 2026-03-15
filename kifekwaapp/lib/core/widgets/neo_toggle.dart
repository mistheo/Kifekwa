import 'package:flutter/material.dart';

import '../theme/app_colors.dart';
import '../theme/neo_brutal_theme.dart';

/// Option pour NeoToggle
class NeoToggleOption<T> {
  const NeoToggleOption({
    required this.value,
    required this.label,
  });

  /// Valeur associée à cette option
  final T value;

  /// Label affiché pour cette option
  final String label;
}

/// Widget NeoToggle - Groupe de boutons segmentés néo-brutaliste.
///
/// Caractéristiques :
/// - Chaque segment a sa propre ombre indépendante
/// - Effet de "cassure" : quand on appuie sur un segment, son ombre se réduit
///   et il s'enfonce indépendamment des autres
/// - Border-radius 12px aux extrémités
/// - Option active colorée, les autres blanches
class NeoToggle<T> extends StatefulWidget {
  const NeoToggle({
    super.key,
    required this.options,
    required this.selectedValue,
    this.onChanged,
    this.color,
    this.enabled = true,
  });

  /// Liste des options disponibles (minimum 2)
  final List<NeoToggleOption<T>> options;

  /// Valeur actuellement sélectionnée
  final T selectedValue;

  /// Callback appelé quand la sélection change
  final ValueChanged<T>? onChanged;

  /// Couleur de fond de l'option sélectionnée (défaut: AppColors.skyBlue)
  final Color? color;

  /// Si false, le toggle est affiché en état disabled (opacity 0.5)
  final bool enabled;

  @override
  State<NeoToggle<T>> createState() => _NeoToggleState<T>();
}

class _NeoToggleState<T> extends State<NeoToggle<T>> {
  int? _pressedIndex;

  /// Détermine si le toggle est interactif
  bool get _isClickable => widget.onChanged != null && widget.enabled;

  /// Couleur de l'option sélectionnée
  Color get _selectedColor => widget.color ?? AppColors.skyBlue;

  void _handleTapDown(TapDownDetails details, int index) {
    if (!_isClickable) return;
    setState(() {
      _pressedIndex = index;
    });
  }

  void _handleTapUp(TapUpDetails details) {
    if (!_isClickable) return;
    setState(() {
      _pressedIndex = null;
    });
  }

  void _handleTapCancel() {
    if (!_isClickable) return;
    setState(() {
      _pressedIndex = null;
    });
  }

  void _handleTap(int index) {
    if (!_isClickable) return;
    final option = widget.options[index];
    if (option.value != widget.selectedValue) {
      widget.onChanged?.call(option.value);
    }
  }

  @override
  Widget build(BuildContext context) {
    Widget content = SizedBox(
      height: NeoBrutalTheme.buttonHeight + NeoBrutalTheme.shadowOffsetY,
      child: Row(
        children: List.generate(widget.options.length, (index) {
          return Expanded(
            child: _NeoToggleSegment(
              option: widget.options[index],
              isSelected: widget.options[index].value == widget.selectedValue,
              isPressed: _pressedIndex == index,
              isFirst: index == 0,
              isLast: index == widget.options.length - 1,
              selectedColor: _selectedColor,
              enabled: widget.enabled,
              onTapDown: (details) => _handleTapDown(details, index),
              onTapUp: _handleTapUp,
              onTapCancel: _handleTapCancel,
              onTap: () => _handleTap(index),
              isClickable: _isClickable,
            ),
          );
        }),
      ),
    );

    if (!widget.enabled) {
      content = Opacity(
        opacity: 0.5,
        child: content,
      );
    }

    return content;
  }
}

/// Widget pour un segment individuel du toggle avec animation
class _NeoToggleSegment<T> extends StatefulWidget {
  const _NeoToggleSegment({
    required this.option,
    required this.isSelected,
    required this.isPressed,
    required this.isFirst,
    required this.isLast,
    required this.selectedColor,
    required this.enabled,
    required this.onTapDown,
    required this.onTapUp,
    required this.onTapCancel,
    required this.onTap,
    required this.isClickable,
  });

  final NeoToggleOption<T> option;
  final bool isSelected;
  final bool isPressed;
  final bool isFirst;
  final bool isLast;
  final Color selectedColor;
  final bool enabled;
  final GestureTapDownCallback onTapDown;
  final GestureTapUpCallback onTapUp;
  final VoidCallback onTapCancel;
  final VoidCallback onTap;
  final bool isClickable;

  @override
  State<_NeoToggleSegment<T>> createState() => _NeoToggleSegmentState<T>();
}

class _NeoToggleSegmentState<T> extends State<_NeoToggleSegment<T>>
    with SingleTickerProviderStateMixin {
  late AnimationController _controller;
  late Animation<double> _animation;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      duration: NeoBrutalTheme.animationDurationFast,
      vsync: this,
    );
    _animation = CurvedAnimation(
      parent: _controller,
      curve: NeoBrutalTheme.animationCurve,
    );
  }

  @override
  void didUpdateWidget(covariant _NeoToggleSegment<T> oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.isPressed && !oldWidget.isPressed) {
      _controller.forward();
    } else if (!widget.isPressed && oldWidget.isPressed) {
      _controller.reverse();
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    // Couleur de fond
    final backgroundColor =
        widget.isSelected ? widget.selectedColor : AppColors.white;

    // Border radius selon position
    BorderRadius borderRadius;
    if (widget.isFirst && widget.isLast) {
      borderRadius = BorderRadius.circular(NeoBrutalTheme.borderRadiusMedium);
    } else if (widget.isFirst) {
      borderRadius = const BorderRadius.only(
        topLeft: Radius.circular(NeoBrutalTheme.borderRadiusMedium),
        bottomLeft: Radius.circular(NeoBrutalTheme.borderRadiusMedium),
      );
    } else if (widget.isLast) {
      borderRadius = const BorderRadius.only(
        topRight: Radius.circular(NeoBrutalTheme.borderRadiusMedium),
        bottomRight: Radius.circular(NeoBrutalTheme.borderRadiusMedium),
      );
    } else {
      borderRadius = BorderRadius.zero;
    }

    // Border: pas de bordure entre les segments
    final border = Border(
      top: const BorderSide(
        color: AppColors.border,
        width: NeoBrutalTheme.borderWidth,
      ),
      bottom: const BorderSide(
        color: AppColors.border,
        width: NeoBrutalTheme.borderWidth,
      ),
      left: widget.isFirst
          ? const BorderSide(
              color: AppColors.border,
              width: NeoBrutalTheme.borderWidth,
            )
          : BorderSide.none,
      right: widget.isLast
          ? const BorderSide(
              color: AppColors.border,
              width: NeoBrutalTheme.borderWidth,
            )
          : BorderSide.none,
    );

    return AnimatedBuilder(
      animation: _animation,
      builder: (context, child) {
        final pressValue = _animation.value;

        // Interpolation de l'ombre (4,4 -> 1,1)
        final shadowOffsetX = NeoBrutalTheme.shadowOffsetX -
            (NeoBrutalTheme.shadowOffsetX -
                    NeoBrutalTheme.shadowOffsetPressed.dx) *
                pressValue;
        final shadowOffsetY = NeoBrutalTheme.shadowOffsetY -
            (NeoBrutalTheme.shadowOffsetY -
                    NeoBrutalTheme.shadowOffsetPressed.dy) *
                pressValue;

        // Translation du segment (suit l'ombre qui se réduit)
        final translateX = (NeoBrutalTheme.shadowOffsetX -
                NeoBrutalTheme.shadowOffsetPressed.dx) *
            pressValue;
        final translateY = (NeoBrutalTheme.shadowOffsetY -
                NeoBrutalTheme.shadowOffsetPressed.dy) *
            pressValue;

        final boxShadow = widget.enabled
            ? [
                BoxShadow(
                  color: AppColors.shadow,
                  offset: Offset(shadowOffsetX, shadowOffsetY),
                  blurRadius: 0,
                  spreadRadius: 0,
                ),
              ]
            : <BoxShadow>[];

        Widget segmentContent = Transform.translate(
          offset: Offset(translateX, translateY),
          child: Container(
            height: NeoBrutalTheme.buttonHeight,
            decoration: BoxDecoration(
              color: backgroundColor,
              borderRadius: borderRadius,
              border: border,
              boxShadow: boxShadow,
            ),
            child: child,
          ),
        );

        if (widget.isClickable) {
          segmentContent = GestureDetector(
            onTapDown: widget.onTapDown,
            onTapUp: widget.onTapUp,
            onTapCancel: widget.onTapCancel,
            onTap: widget.onTap,
            behavior: HitTestBehavior.opaque,
            child: segmentContent,
          );
        }

        return segmentContent;
      },
      child: Center(
        child: Text(
          widget.option.label,
          style: TextStyle(
            fontSize: 14.0,
            fontWeight: widget.isSelected ? FontWeight.w700 : FontWeight.w600,
            color: AppColors.border,
          ),
        ),
      ),
    );
  }
}
