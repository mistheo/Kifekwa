/// Response model for successful user registration.
///
/// Contains the user ID, username, and most importantly the recovery code
/// that the user MUST save securely (displayed only once).
class RegisterResponse {
  const RegisterResponse({
    required this.id,
    required this.username,
    required this.recoveryCode,
    required this.message,
  });

  /// User's unique identifier (UUID)
  final String id;

  /// User's username
  final String username;

  /// One-time recovery code (format XXXX-XXXX).
  /// This code is displayed ONLY ONCE and cannot be retrieved later.
  final String recoveryCode;

  /// Success message
  final String message;

  factory RegisterResponse.fromJson(Map<String, dynamic> json) {
    return RegisterResponse(
      id: json['id'] as String,
      username: json['username'] as String,
      recoveryCode: json['recovery_code'] as String,
      message: json['message'] as String? ?? 'User registered successfully',
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'username': username,
      'recovery_code': recoveryCode,
      'message': message,
    };
  }
}
