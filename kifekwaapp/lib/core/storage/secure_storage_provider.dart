import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'secure_storage.dart';

/// Provider for the [SecureStorageService].
///
/// This is a singleton provider that provides access to secure token storage.
/// Use this provider to read/write JWT tokens throughout the application.
///
/// Example usage:
/// ```dart
/// final storage = ref.read(secureStorageServiceProvider);
/// await storage.saveTokens(accessToken: '...', refreshToken: '...');
/// ```
final secureStorageServiceProvider = Provider<SecureStorageService>((ref) {
  return SecureStorageService();
});
