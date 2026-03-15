import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../auth/auth_state_provider.dart';
import '../storage/secure_storage_provider.dart';
import 'api_interceptors.dart';
import 'auth_interceptor.dart';

/// Base URL for the API server (development environment).
const String _baseUrl = 'http://192.168.1.121:8000/api';

/// Connection timeout duration.
const Duration _connectTimeout = Duration(seconds: 30);

/// Receive timeout duration.
const Duration _receiveTimeout = Duration(seconds: 30);

/// Send timeout duration.
const Duration _sendTimeout = Duration(seconds: 30);

/// Provider for the configured Dio HTTP client.
///
/// This provider creates a singleton Dio instance with:
/// - Base URL configured for the API server
/// - Timeouts for connection, send, and receive operations
/// - JSON content type headers
/// - Auth interceptor for automatic Bearer token injection and refresh
/// - Logging interceptor for debug builds
/// - Error interceptor for consistent error handling
///
/// Usage:
/// ```dart
/// final dio = ref.watch(dioProvider);
/// final response = await dio.get('/users/me');
/// ```
final dioProvider = Provider<Dio>((ref) {
  final dio = Dio(
    BaseOptions(
      baseUrl: _baseUrl,
      connectTimeout: _connectTimeout,
      receiveTimeout: _receiveTimeout,
      sendTimeout: _sendTimeout,
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
      },
      validateStatus: (status) {
        // Only accept 2xx status codes as successful
        // 4xx responses will trigger ErrorInterceptor.onError
        return status != null && status >= 200 && status < 300;
      },
    ),
  );

  // Get storage and auth services for the AuthInterceptor
  final storage = ref.read(secureStorageServiceProvider);
  final authNotifier = ref.read(authStateProvider.notifier);

  // Create AuthInterceptor with callbacks to storage and auth services
  final authInterceptor = AuthInterceptor(
    getAccessToken: storage.getAccessToken,
    getRefreshToken: storage.getRefreshToken,
    saveTokens: ({required accessToken, required refreshToken}) async {
      await storage.saveTokens(
        accessToken: accessToken,
        refreshToken: refreshToken,
      );
      // Update auth state with new access token
      authNotifier.updateAccessToken(accessToken);
    },
    onAuthFailure: authNotifier.setUnauthenticated,
    baseUrl: _baseUrl,
  );

  // Add interceptors in order:
  // 1. AuthInterceptor - injects Bearer token and handles 401 refresh
  // 2. LoggingInterceptor - logs all requests/responses (debug only)
  // 3. ErrorInterceptor - transforms errors into ApiException
  dio.interceptors.addAll([
    authInterceptor,
    LoggingInterceptor(),
    ErrorInterceptor(),
  ]);

  return dio;
});

/// Provider for making API calls with automatic error handling.
///
/// This is a convenience provider that wraps Dio and provides
/// helper methods for common HTTP operations.
final apiClientProvider = Provider<ApiClient>((ref) {
  final dio = ref.watch(dioProvider);
  return ApiClient(dio);
});

/// API client wrapper providing typed HTTP methods.
///
/// Wraps Dio to provide convenient methods for API calls
/// with consistent error handling.
class ApiClient {
  final Dio _dio;

  ApiClient(this._dio);

  /// GET request to the specified endpoint.
  Future<Response<T>> get<T>(
    String path, {
    Map<String, dynamic>? queryParameters,
    Options? options,
  }) {
    return _dio.get<T>(
      path,
      queryParameters: queryParameters,
      options: options,
    );
  }

  /// POST request to the specified endpoint.
  Future<Response<T>> post<T>(
    String path, {
    dynamic data,
    Map<String, dynamic>? queryParameters,
    Options? options,
  }) {
    return _dio.post<T>(
      path,
      data: data,
      queryParameters: queryParameters,
      options: options,
    );
  }

  /// PUT request to the specified endpoint.
  Future<Response<T>> put<T>(
    String path, {
    dynamic data,
    Map<String, dynamic>? queryParameters,
    Options? options,
  }) {
    return _dio.put<T>(
      path,
      data: data,
      queryParameters: queryParameters,
      options: options,
    );
  }

  /// PATCH request to the specified endpoint.
  Future<Response<T>> patch<T>(
    String path, {
    dynamic data,
    Map<String, dynamic>? queryParameters,
    Options? options,
  }) {
    return _dio.patch<T>(
      path,
      data: data,
      queryParameters: queryParameters,
      options: options,
    );
  }

  /// DELETE request to the specified endpoint.
  Future<Response<T>> delete<T>(
    String path, {
    dynamic data,
    Map<String, dynamic>? queryParameters,
    Options? options,
  }) {
    return _dio.delete<T>(
      path,
      data: data,
      queryParameters: queryParameters,
      options: options,
    );
  }
}
