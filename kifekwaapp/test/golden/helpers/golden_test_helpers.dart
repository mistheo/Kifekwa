import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kifekwaapp/core/theme/app_colors.dart';
import 'package:kifekwaapp/core/theme/neo_brutal_theme.dart';
import 'package:kifekwaapp/core/theme/app_theme.dart';

/// Classe utilitaire pour la configuration des golden tests.
///
/// Fournit des wrappers, des tailles de surface standardisées,
/// et des helpers pour simuler les états interactifs.
class GoldenTestHelpers {
  GoldenTestHelpers._();

  // ============================================
  // TAILLES DE SURFACE STANDARDISÉES
  // ============================================

  /// Taille standard pour la plupart des widgets (400x300)
  static const Size kGoldenSurfaceSize = Size(400, 300);

  /// Taille compacte pour les petits widgets (200x100)
  static const Size kGoldenSurfaceSizeSmall = Size(200, 100);

  /// Taille pour les boutons (250x100)
  static const Size kGoldenSurfaceSizeButton = Size(250, 100);

  /// Taille pour les FAB (150x150)
  static const Size kGoldenSurfaceSizeFab = Size(150, 150);

  /// Taille pour les dialogs (450x400)
  static const Size kGoldenSurfaceSizeDialog = Size(450, 400);

  /// Taille pour les bottom sheets (400x500)
  static const Size kGoldenSurfaceSizeBottomSheet = Size(400, 500);

  /// Taille pour les toggles (350x100)
  static const Size kGoldenSurfaceSizeToggle = Size(350, 100);

  /// Taille pour les chips (200x80)
  static const Size kGoldenSurfaceSizeChip = Size(200, 80);

  /// Taille pour les cards (250x150)
  static const Size kGoldenSurfaceSizeCard = Size(250, 150);

  // ============================================
  // THÈME DE TEST
  // ============================================

  /// Thème de test avec polices bundlées.
  ///
  /// Utilise les polices chargées depuis assets/fonts au lieu de google_fonts
  /// pour un rendu déterministe dans les golden tests.
  static ThemeData get testTheme {
    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.light,
      scaffoldBackgroundColor: AppColors.cream,
      colorScheme: ColorScheme.light(
        primary: AppColors.hotPink,
        secondary: AppColors.skyBlue,
        surface: AppColors.cream,
        onSurface: AppColors.border,
        outline: AppColors.border,
        shadow: AppColors.shadow,
      ),
      textTheme: const TextTheme(
        // Display - Syne ExtraBold
        displayLarge: TextStyle(
          fontFamily: 'Syne',
          fontSize: 57,
          fontWeight: FontWeight.w800,
          color: AppColors.border,
          letterSpacing: -0.25,
        ),
        displayMedium: TextStyle(
          fontFamily: 'Syne',
          fontSize: 45,
          fontWeight: FontWeight.w800,
          color: AppColors.border,
        ),
        displaySmall: TextStyle(
          fontFamily: 'Syne',
          fontSize: 36,
          fontWeight: FontWeight.w700,
          color: AppColors.border,
        ),
        // Headline - Syne Bold
        headlineLarge: TextStyle(
          fontFamily: 'Syne',
          fontSize: 32,
          fontWeight: FontWeight.w700,
          color: AppColors.border,
        ),
        headlineMedium: TextStyle(
          fontFamily: 'Syne',
          fontSize: 28,
          fontWeight: FontWeight.w700,
          color: AppColors.border,
        ),
        headlineSmall: TextStyle(
          fontFamily: 'Syne',
          fontSize: 24,
          fontWeight: FontWeight.w600,
          color: AppColors.border,
        ),
        // Title - Syne SemiBold
        titleLarge: TextStyle(
          fontFamily: 'Syne',
          fontSize: 22,
          fontWeight: FontWeight.w600,
          color: AppColors.border,
        ),
        titleMedium: TextStyle(
          fontFamily: 'Syne',
          fontSize: 16,
          fontWeight: FontWeight.w600,
          color: AppColors.border,
          letterSpacing: 0.15,
        ),
        titleSmall: TextStyle(
          fontFamily: 'Syne',
          fontSize: 14,
          fontWeight: FontWeight.w600,
          color: AppColors.border,
          letterSpacing: 0.1,
        ),
        // Body - Space Mono
        bodyLarge: TextStyle(
          fontFamily: 'SpaceMono',
          fontSize: 16,
          fontWeight: FontWeight.w400,
          color: AppColors.border,
          letterSpacing: 0.5,
        ),
        bodyMedium: TextStyle(
          fontFamily: 'SpaceMono',
          fontSize: 14,
          fontWeight: FontWeight.w400,
          color: AppColors.border,
          letterSpacing: 0.25,
        ),
        bodySmall: TextStyle(
          fontFamily: 'SpaceMono',
          fontSize: 12,
          fontWeight: FontWeight.w400,
          color: AppColors.border,
          letterSpacing: 0.4,
        ),
        // Label - Space Mono Bold
        labelLarge: TextStyle(
          fontFamily: 'SpaceMono',
          fontSize: 14,
          fontWeight: FontWeight.w700,
          color: AppColors.border,
          letterSpacing: 0.1,
        ),
        labelMedium: TextStyle(
          fontFamily: 'SpaceMono',
          fontSize: 12,
          fontWeight: FontWeight.w700,
          color: AppColors.border,
          letterSpacing: 0.5,
        ),
        labelSmall: TextStyle(
          fontFamily: 'SpaceMono',
          fontSize: 11,
          fontWeight: FontWeight.w700,
          color: AppColors.border,
          letterSpacing: 0.5,
        ),
      ),
      extensions: const [
        NeoBrutalThemeExtension(),
      ],
    );
  }

  // ============================================
  // WRAPPERS
  // ============================================

  /// Enveloppe un widget dans un environnement de test contrôlé.
  ///
  /// [child] Le widget à tester
  /// [backgroundColor] Couleur de fond (défaut: cream)
  static Widget wrapForGolden(
    Widget child, {
    Color backgroundColor = AppColors.cream,
  }) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      theme: testTheme,
      home: Scaffold(
        backgroundColor: backgroundColor,
        body: Center(
          child: RepaintBoundary(
            child: child,
          ),
        ),
      ),
    );
  }

  /// Enveloppe un widget avec du padding pour les golden tests.
  ///
  /// [child] Le widget à envelopper
  /// [padding] Padding autour du widget (défaut: 16 tous côtés)
  /// [backgroundColor] Couleur de fond (défaut: cream)
  static Widget wrapWithPadding(
    Widget child, {
    EdgeInsets padding = const EdgeInsets.all(16),
    Color backgroundColor = AppColors.cream,
  }) {
    return Container(
      padding: padding,
      color: backgroundColor,
      child: child,
    );
  }

  // ============================================
  // CHEMINS GOLDEN
  // ============================================

  /// Génère le chemin d'un fichier golden selon la convention de nommage.
  ///
  /// Format: goldens/{widget}/{widget}_{color}_{variant}_{state}.png
  ///
  /// [widget] Nom du widget (ex: 'neo_button')
  /// [color] Nom de la couleur (ex: 'skyBlue')
  /// [variant] Variante du widget (ex: 'standard', 'small')
  /// [state] État du widget (ex: 'normal', 'pressed', 'disabled')
  static String goldenPath({
    required String widget,
    required String color,
    required String variant,
    required String state,
  }) {
    return 'goldens/$widget/${widget}_${color}_${variant}_$state.png';
  }

  /// Génère un chemin golden simplifié sans variante.
  static String goldenPathSimple({
    required String widget,
    required String variant,
    required String state,
  }) {
    return 'goldens/$widget/${widget}_${variant}_$state.png';
  }

  // ============================================
  // HELPERS DE TEST
  // ============================================

  /// Configure la surface et pompe le widget.
  ///
  /// [tester] Le WidgetTester
  /// [widget] Le widget à tester (doit être enveloppé avec wrapForGolden)
  /// [surfaceSize] Taille de la surface de rendu
  static Future<void> pumpAndSettle(
    WidgetTester tester,
    Widget widget, {
    Size surfaceSize = kGoldenSurfaceSize,
  }) async {
    await tester.binding.setSurfaceSize(surfaceSize);
    addTearDown(() => tester.binding.setSurfaceSize(null));
    await tester.pumpWidget(widget);
    await tester.pumpAndSettle();
  }

  /// Simule l'état pressé d'un widget interactif.
  ///
  /// IMPORTANT: Le geste n'est PAS relâché pour capturer l'état pressé.
  /// Utilisez cette méthode juste avant matchesGoldenFile.
  ///
  /// [tester] Le WidgetTester
  /// [finder] Le finder pour localiser le widget
  static Future<TestGesture> simulatePressed(
    WidgetTester tester,
    Finder finder,
  ) async {
    final center = tester.getCenter(finder);
    final gesture = await tester.startGesture(center);
    await tester.pump(const Duration(milliseconds: 100));
    return gesture;
  }

  /// Compare le widget avec un fichier golden.
  ///
  /// [tester] Le WidgetTester
  /// [goldenPath] Chemin du fichier golden
  static Future<void> matchGolden(
    WidgetTester tester,
    String goldenPath,
  ) async {
    await expectLater(
      find.byType(MaterialApp),
      matchesGoldenFile(goldenPath),
    );
  }
}

/// Extension pour simplifier l'écriture des golden tests.
extension GoldenTestExtension on WidgetTester {
  /// Pompe un widget pour un golden test avec la taille de surface spécifiée.
  Future<void> pumpForGolden(
    Widget widget, {
    Size surfaceSize = const Size(400, 300),
  }) async {
    await GoldenTestHelpers.pumpAndSettle(this, widget, surfaceSize: surfaceSize);
  }

  /// Simule l'état pressé et retourne le geste.
  Future<TestGesture> pressWidget(Finder finder) async {
    return GoldenTestHelpers.simulatePressed(this, finder);
  }

  /// Compare avec un fichier golden.
  Future<void> expectGolden(String path) async {
    await GoldenTestHelpers.matchGolden(this, path);
  }
}
