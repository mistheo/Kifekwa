import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Service for securely storing JWT tokens using platform-specific secure storage.
///
/// Uses:
/// - Android: EncryptedSharedPreferences (requires API 23+)
/// - iOS: Keychain with first_unlock accessibility
/// - Web: Encrypted localStorage (less secure than native)
/// - Desktop: Platform-specific secure storage
class SecureStorageService {
  final FlutterSecureStorage _storage;

  static const _accessTokenKey = 'access_token';
  static const _refreshTokenKey = 'refresh_token';

  SecureStorageService()
      : _storage = const FlutterSecureStorage(
          iOptions: IOSOptions(
            accessibility: KeychainAccessibility.first_unlock,
          ),
        );

  /// Saves both access and refresh tokens to secure storage.
  Future<void> saveTokens({
    required String accessToken,
    required String refreshToken,
  }) async {
    await Future.wait([
      _storage.write(key: _accessTokenKey, value: accessToken),
      _storage.write(key: _refreshTokenKey, value: refreshToken),
    ]);
  }

  /// Retrieves the access token from secure storage.
  ///
  /// Returns `null` if no token is stored.
  Future<String?> getAccessToken() async {
    return _storage.read(key: _accessTokenKey);
  }

  /// Retrieves the refresh token from secure storage.
  ///
  /// Returns `null` if no token is stored.
  Future<String?> getRefreshToken() async {
    return _storage.read(key: _refreshTokenKey);
  }

  /// Removes all stored tokens from secure storage.
  ///
  /// Call this method on logout or when tokens are invalidated.
  Future<void> clearTokens() async {
    await Future.wait([
      _storage.delete(key: _accessTokenKey),
      _storage.delete(key: _refreshTokenKey),
    ]);
  }

  /// Checks if tokens exist in secure storage.
  ///
  /// Returns `true` if an access token is stored, `false` otherwise.
  /// Useful for quickly checking auth state without retrieving the token.
  Future<bool> hasTokens() async {
    final token = await _storage.read(key: _accessTokenKey);
    return token != null && token.isNotEmpty;
  }
}
