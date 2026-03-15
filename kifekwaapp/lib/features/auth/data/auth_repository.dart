import 'package:dio/dio.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/api_endpoints.dart';
import 'models/login_response.dart';
import 'models/register_response.dart';

/// Repository pour les opérations d'authentification.
///
/// Gère les appels API pour login, register, logout et refresh token.
class AuthRepository {
  const AuthRepository(this._apiClient);

  final ApiClient _apiClient;

  /// Inscrit un nouvel utilisateur.
  ///
  /// Retourne un [RegisterResponse] contenant le code de récupération
  /// que l'utilisateur doit sauvegarder.
  ///
  /// Throws [DioException] en cas d'erreur réseau ou API.
  Future<RegisterResponse> register({
    required String username,
    required String password,
    String? displayName,
  }) async {
    final response = await _apiClient.post<Map<String, dynamic>>(
      ApiEndpoints.authRegister,
      data: {
        'username': username,
        'password': password,
        if (displayName != null && displayName.isNotEmpty)
          'display_name': displayName,
      },
    );

    return RegisterResponse.fromJson(response.data!);
  }

  /// Connecte un utilisateur avec son identifiant et mot de passe.
  ///
  /// Throws [DioException] en cas d'erreur réseau ou API.
  Future<LoginResponse> login({
    required String identifier,
    required String password,
  }) async {
    final response = await _apiClient.post<Map<String, dynamic>>(
      ApiEndpoints.authLogin,
      data: {
        'identifier': identifier,
        'password': password,
      },
    );

    return LoginResponse.fromJson(response.data!);
  }

  /// Déconnecte l'utilisateur actuel.
  ///
  /// Invalide le token actuel côté serveur.
  Future<void> logout({required String accessToken}) async {
    await _apiClient.post(
      ApiEndpoints.authLogout,
      options: Options(
        headers: {
          'Authorization': 'Bearer $accessToken',
        },
      ),
    );
  }

  /// Rafraîchit l'access token avec le refresh token.
  ///
  /// Retourne un nouveau access token.
  Future<String> refreshToken({required String refreshToken}) async {
    final response = await _apiClient.post<Map<String, dynamic>>(
      ApiEndpoints.authRefresh,
      data: {
        'refresh_token': refreshToken,
      },
    );

    return response.data!['access_token'] as String;
  }

  /// Récupère un compte en utilisant le code de récupération.
  ///
  /// Réinitialise le mot de passe et génère un nouveau code de récupération.
  /// Retourne le nouveau code de récupération que l'utilisateur doit sauvegarder.
  ///
  /// Throws [DioException] en cas d'erreur réseau ou API.
  Future<String> recover({
    required String username,
    required String recoveryCode,
    required String newPassword,
  }) async {
    final response = await _apiClient.post<Map<String, dynamic>>(
      ApiEndpoints.authRecover,
      data: {
        'username': username,
        'recovery_code': recoveryCode,
        'new_password': newPassword,
      },
    );

    return response.data!['new_recovery_code'] as String;
  }
}
