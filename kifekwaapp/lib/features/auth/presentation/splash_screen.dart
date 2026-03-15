import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/neo_brutal_theme.dart';
import '../../../core/widgets/neo_card.dart';

/// SplashScreen affiché au lancement de l'application.
///
/// Affiche le logo K? dans un NeoCard hotPink, le nom "Kifekwa?"
/// et une animation de points de chargement pendant la vérification
/// du token d'authentification.
class SplashScreen extends StatelessWidget {
  const SplashScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.cream,
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            // Logo K? dans un NeoCard hotPink 100×100
            SizedBox(
              width: 100,
              height: 100,
              child: NeoCard(
                color: AppColors.hotPink,
                style: NeoCardStyle.elevated,
                borderWidth: NeoBrutalTheme.borderWidthExtraThick,
                padding: EdgeInsets.zero,
                child: Center(
                  child: Text(
                    'K?',
                    style: GoogleFonts.syne(
                      fontSize: 40,
                      fontWeight: FontWeight.w800,
                      color: AppColors.border,
                    ),
                  ),
                ),
              ),
            ),

            const SizedBox(height: 24),

            // Nom complet "Kifekwa?"
            Text(
              'Kifekwa?',
              style: GoogleFonts.syne(
                fontSize: 32,
                fontWeight: FontWeight.w800,
                color: AppColors.border,
              ),
            ),

            const SizedBox(height: 32),

            // Animation de points de chargement
            const LoadingDots(),
          ],
        ),
      ),
    );
  }
}

/// Widget d'animation de 3 points clignotants.
///
/// Les points apparaissent et disparaissent en séquence avec un
/// décalage de 200ms entre chaque point, créant un effet de vague.
class LoadingDots extends StatefulWidget {
  const LoadingDots({
    super.key,
    this.color,
    this.dotSize = 10.0,
    this.spacing = 8.0,
  });

  /// Couleur des points (défaut: hotPink)
  final Color? color;

  /// Taille de chaque point en pixels
  final double dotSize;

  /// Espacement entre les points
  final double spacing;

  @override
  State<LoadingDots> createState() => _LoadingDotsState();
}

class _LoadingDotsState extends State<LoadingDots>
    with SingleTickerProviderStateMixin {
  late AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      duration: const Duration(milliseconds: 1200),
      vsync: this,
    )..repeat();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final color = widget.color ?? AppColors.hotPink;

    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        _AnimatedDot(
          controller: _controller,
          color: color,
          size: widget.dotSize,
          interval: const Interval(0.0, 0.5, curve: Curves.easeInOut),
        ),
        SizedBox(width: widget.spacing),
        _AnimatedDot(
          controller: _controller,
          color: color,
          size: widget.dotSize,
          interval: const Interval(0.2, 0.7, curve: Curves.easeInOut),
        ),
        SizedBox(width: widget.spacing),
        _AnimatedDot(
          controller: _controller,
          color: color,
          size: widget.dotSize,
          interval: const Interval(0.4, 0.9, curve: Curves.easeInOut),
        ),
      ],
    );
  }
}

/// Un point individuel avec animation de fade et scale.
class _AnimatedDot extends StatelessWidget {
  const _AnimatedDot({
    required this.controller,
    required this.color,
    required this.size,
    required this.interval,
  });

  final AnimationController controller;
  final Color color;
  final double size;
  final Interval interval;

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: controller,
      builder: (context, child) {
        // Calculer la valeur d'animation dans l'intervalle
        final progress = interval.transform(controller.value);
        // Créer un effet de pulsation (0 -> 1 -> 0)
        final pulse = (progress <= 0.5)
            ? progress * 2 // 0 -> 1 pendant la première moitié
            : 2 - (progress * 2); // 1 -> 0 pendant la seconde moitié

        return Opacity(
          opacity: 0.3 + (pulse * 0.7), // Opacity entre 0.3 et 1.0
          child: Transform.scale(
            scale: 0.8 + (pulse * 0.2), // Scale entre 0.8 et 1.0
            child: Container(
              width: size,
              height: size,
              decoration: BoxDecoration(
                color: color,
                shape: BoxShape.circle,
                border: Border.all(
                  color: AppColors.border,
                  width: 1.5,
                ),
              ),
            ),
          ),
        );
      },
    );
  }
}
