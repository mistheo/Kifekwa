/// Represents the authentication status of the application.
///
/// This is a minimal auth state used primarily for routing decisions.
/// The full auth implementation will be handled in the auth feature.
enum AuthStatus {
  /// Initial state, checking for existing token.
  unknown,

  /// User is authenticated with valid token.
  authenticated,

  /// User is not authenticated (no token or invalid token).
  unauthenticated,
}

/// Auth state class holding current authentication status.
///
/// This class is immutable and provides factory constructors for
/// creating instances in different states.
class AuthState {
  /// The current authentication status.
  final AuthStatus status;

  /// The access token if authenticated, null otherwise.
  final String? accessToken;

  /// Creates an [AuthState] with the given [status] and optional [accessToken].
  const AuthState({
    this.status = AuthStatus.unknown,
    this.accessToken,
  });

  /// Creates an [AuthState] in the unknown state.
  const AuthState.unknown()
      : status = AuthStatus.unknown,
        accessToken = null;

  /// Creates an [AuthState] in the authenticated state with the given [token].
  const AuthState.authenticated(String token)
      : status = AuthStatus.authenticated,
        accessToken = token;

  /// Creates an [AuthState] in the unauthenticated state.
  const AuthState.unauthenticated()
      : status = AuthStatus.unauthenticated,
        accessToken = null;

  /// Returns true if the user is authenticated.
  bool get isAuthenticated => status == AuthStatus.authenticated;

  /// Returns true if the user is not authenticated.
  bool get isUnauthenticated => status == AuthStatus.unauthenticated;

  /// Returns true if the auth status is unknown (still checking).
  bool get isUnknown => status == AuthStatus.unknown;

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;
    return other is AuthState &&
        other.status == status &&
        other.accessToken == accessToken;
  }

  @override
  int get hashCode => Object.hash(status, accessToken);

  @override
  String toString() => 'AuthState(status: $status, hasToken: ${accessToken != null})';
}
