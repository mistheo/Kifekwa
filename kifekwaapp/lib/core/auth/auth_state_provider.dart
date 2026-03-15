import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../storage/secure_storage_provider.dart';
import 'auth_state.dart';

/// Notifier for managing authentication state.
///
/// This notifier integrates with [SecureStorageService] to persist
/// JWT tokens securely across app restarts.
class AuthStateNotifier extends Notifier<AuthState> {
  @override
  AuthState build() {
    _checkInitialAuthState();
    return const AuthState.unknown();
  }

  Future<void> _checkInitialAuthState() async {
    final storage = ref.read(secureStorageServiceProvider);

    try {
      // Run auth check and minimum delay in parallel
      // to ensure splash screen is visible for at least 2 seconds
      final results = await Future.wait([
        storage.getAccessToken(),
        Future.delayed(const Duration(seconds: 2)),
      ]);

      final accessToken = results[0] as String?;

      if (accessToken != null && accessToken.isNotEmpty) {
        state = AuthState.authenticated(accessToken);
      } else {
        state = const AuthState.unauthenticated();
      }
    } catch (e) {
      // If secure storage fails, default to unauthenticated
      state = const AuthState.unauthenticated();
    }
  }

  /// Called when user successfully logs in.
  ///
  /// Saves tokens to secure storage and updates auth state.
  Future<void> setAuthenticated({
    required String accessToken,
    required String refreshToken,
  }) async {
    final storage = ref.read(secureStorageServiceProvider);
    await storage.saveTokens(
      accessToken: accessToken,
      refreshToken: refreshToken,
    );
    state = AuthState.authenticated(accessToken);
  }

  /// Called when user logs out or token is invalidated.
  ///
  /// Clears tokens from secure storage and updates auth state.
  Future<void> setUnauthenticated() async {
    final storage = ref.read(secureStorageServiceProvider);
    await storage.clearTokens();
    state = const AuthState.unauthenticated();
  }

  /// Reset to unknown state (for testing or re-checking auth).
  void reset() {
    state = const AuthState.unknown();
  }

  /// Updates the access token without modifying storage.
  ///
  /// Called by AuthInterceptor after successful token refresh.
  /// Storage is already updated by the interceptor.
  void updateAccessToken(String accessToken) {
    state = AuthState.authenticated(accessToken);
  }
}

/// Provider for the authentication state.
///
/// Watch this provider to react to auth state changes.
/// The router uses this to determine redirects.
final authStateProvider = NotifierProvider<AuthStateNotifier, AuthState>(() {
  return AuthStateNotifier();
});
