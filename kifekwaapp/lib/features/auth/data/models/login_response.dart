/// Modèle de réponse pour l'endpoint de login.
///
/// Correspond au schema Python `LoginResponse` du backend.
class LoginResponse {
  const LoginResponse({
    required this.accessToken,
    required this.refreshToken,
    required this.tokenType,
    required this.accessTokenExpiresAt,
    required this.refreshTokenExpiresAt,
    required this.user,
  });

  /// JWT access token pour l'authentification API
  final String accessToken;

  /// JWT refresh token pour obtenir de nouveaux access tokens
  final String refreshToken;

  /// Type de token (toujours "bearer")
  final String tokenType;

  /// Timestamp Unix d'expiration de l'access token
  final int accessTokenExpiresAt;

  /// Timestamp Unix d'expiration du refresh token
  final int refreshTokenExpiresAt;

  /// Informations utilisateur
  final UserInfo user;

  factory LoginResponse.fromJson(Map<String, dynamic> json) {
    return LoginResponse(
      accessToken: json['access_token'] as String,
      refreshToken: json['refresh_token'] as String,
      tokenType: json['token_type'] as String? ?? 'bearer',
      accessTokenExpiresAt: json['access_token_expires_at'] as int,
      refreshTokenExpiresAt: json['refresh_token_expires_at'] as int,
      user: UserInfo.fromJson(json['user'] as Map<String, dynamic>),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'access_token': accessToken,
      'refresh_token': refreshToken,
      'token_type': tokenType,
      'access_token_expires_at': accessTokenExpiresAt,
      'refresh_token_expires_at': refreshTokenExpiresAt,
      'user': user.toJson(),
    };
  }
}

/// Informations utilisateur retournées après login.
class UserInfo {
  const UserInfo({
    required this.id,
    required this.username,
    required this.role,
    this.displayName,
  });

  /// UUID de l'utilisateur
  final String id;

  /// Nom d'utilisateur
  final String username;

  /// Rôle de l'utilisateur (user, admin, super_admin)
  final String role;

  /// Nom d'affichage (optionnel)
  final String? displayName;

  factory UserInfo.fromJson(Map<String, dynamic> json) {
    return UserInfo(
      id: json['id'] as String,
      username: json['username'] as String,
      role: json['role'] as String? ?? 'user',
      displayName: json['display_name'] as String?,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'username': username,
      'role': role,
      if (displayName != null) 'display_name': displayName,
    };
  }
}
