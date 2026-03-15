import 'dart:async';
import 'dart:io';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

/// Configuration globale des tests Flutter.
///
/// Ce fichier est automatiquement chargé avant l'exécution des tests.
/// Il configure le chargement des polices pour un rendu déterministe
/// dans les golden tests.
Future<void> testExecutable(FutureOr<void> Function() testMain) async {
  TestWidgetsFlutterBinding.ensureInitialized();

  // Charger les polices bundlées pour les golden tests
  await _loadFonts();

  return testMain();
}

/// Charge les polices Syne et Space Mono depuis les assets
Future<void> _loadFonts() async {
  final fontManifest = await rootBundle.loadString('FontManifest.json');

  // Charger Syne (variable font)
  final syneLoader = FontLoader('Syne');
  try {
    final syneData = await rootBundle.load('assets/fonts/Syne/Syne[wght].ttf');
    syneLoader.addFont(Future.value(syneData));
    await syneLoader.load();
  } catch (e) {
    // En mode test, le chemin peut varier
    stderr.writeln('Warning: Could not load Syne font: $e');
  }

  // Charger Space Mono
  final spaceMonoLoader = FontLoader('SpaceMono');
  try {
    final regularData =
        await rootBundle.load('assets/fonts/SpaceMono/SpaceMono-Regular.ttf');
    final boldData =
        await rootBundle.load('assets/fonts/SpaceMono/SpaceMono-Bold.ttf');
    spaceMonoLoader.addFont(Future.value(regularData));
    spaceMonoLoader.addFont(Future.value(boldData));
    await spaceMonoLoader.load();
  } catch (e) {
    stderr.writeln('Warning: Could not load SpaceMono font: $e');
  }
}
