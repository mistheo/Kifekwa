import 'dart:async';
import 'dart:developer' as developer;

import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';

import 'api_endpoints.dart';

/// Callback type for retrieving tokens from secure storage.
typedef TokenGetter = Future<String?> Function();

/// Callback type for saving new tokens after refresh.
typedef TokenSaver = Future<void> Function({
  required String accessToken,
  required String refreshToken,
});

/// Callback type for handling authentication failure (logout).
typedef AuthFailureCallback = Future<void> Function();

/// Interceptor that handles JWT authentication for all API requests.
///
/// This interceptor provides:
/// - Automatic Bearer token injection on all requests
/// - Automatic token refresh on 401 responses
/// - Request queuing during token refresh to avoid multiple refresh attempts
/// - Automatic logout on refresh failure
///
/// Usage:
/// ```dart
/// final authInterceptor = AuthInterceptor(
///   getAccessToken: () => storage.getAccessToken(),
///   getRefreshToken: () => storage.getRefreshToken(),
///   saveTokens: storage.saveTokens,
///   onAuthFailure: authNotifier.setUnauthenticated,
///   baseUrl: 'http://api.example.com',
/// );
/// dio.interceptors.add(authInterceptor);
/// ```
class AuthInterceptor extends QueuedInterceptor {
  AuthInterceptor({
    required this.getAccessToken,
    required this.getRefreshToken,
    required this.saveTokens,
    required this.onAuthFailure,
    required this.baseUrl,
  });

  /// Callback to retrieve the current access token.
  final TokenGetter getAccessToken;

  /// Callback to retrieve the current refresh token.
  final TokenGetter getRefreshToken;

  /// Callback to save new tokens after successful refresh.
  final TokenSaver saveTokens;

  /// Callback invoked when authentication fails (refresh failed or no refresh token).
  final AuthFailureCallback onAuthFailure;

  /// Base URL for API requests (used for refresh token request).
  final String baseUrl;

  /// Flag to prevent multiple simultaneous refresh attempts.
  bool _isRefreshing = false;

  /// Completer to coordinate requests waiting for token refresh.
  Completer<String?>? _refreshCompleter;

  /// Routes that should not have the Authorization header added.
  static const _publicRoutes = [
    ApiEndpoints.authLogin,
    ApiEndpoints.authRegister,
    ApiEndpoints.authRefresh,
    ApiEndpoints.authRecover,
    ApiEndpoints.health,
    ApiEndpoints.ready,
  ];

  @override
  Future<void> onRequest(
    RequestOptions options,
    RequestInterceptorHandler handler,
  ) async {
    // Skip auth header for public routes
    if (_isPublicRoute(options.path)) {
      return handler.next(options);
    }

    // Skip if Authorization header is already set (manual override)
    if (options.headers.containsKey('Authorization')) {
      return handler.next(options);
    }

    // Add Bearer token if available
    final accessToken = await getAccessToken();
    if (accessToken != null && accessToken.isNotEmpty) {
      options.headers['Authorization'] = 'Bearer $accessToken';
      _log('>>> Added Bearer token to ${options.method} ${options.path}');
    }

    handler.next(options);
  }

  @override
  Future<void> onResponse(
    Response response,
    ResponseInterceptorHandler handler,
  ) async {
    // Handle 401 responses (since validateStatus accepts status < 500)
    if (response.statusCode == 401) {
      // Skip for public routes (invalid credentials, not expired token)
      if (_isPublicRoute(response.requestOptions.path)) {
        return handler.next(response);
      }

      // Skip if this is a refresh request that returned 401
      if (response.requestOptions.path == ApiEndpoints.authRefresh) {
        _log('!!! Refresh token request returned 401, logging out');
        await _handleAuthFailure();
        return handler.next(response);
      }

      _log('!!! 401 response for ${response.requestOptions.path}, attempting refresh');

      // Try to refresh the token
      final newAccessToken = await _refreshAccessToken();

      if (newAccessToken == null) {
        // Refresh failed, return the original 401 response
        return handler.next(response);
      }

      // Retry the original request with the new token
      try {
        final retryResponse = await _retryRequest(
          response.requestOptions,
          newAccessToken,
        );
        return handler.resolve(retryResponse);
      } on DioException {
        // Retry failed, return the original 401 response
        return handler.next(response);
      }
    }

    handler.next(response);
  }

  @override
  Future<void> onError(
    DioException err,
    ErrorInterceptorHandler handler,
  ) async {
    // Only handle 401 Unauthorized errors
    if (err.response?.statusCode != 401) {
      return handler.next(err);
    }

    // Skip refresh logic for public routes (invalid credentials, not expired token)
    if (_isPublicRoute(err.requestOptions.path)) {
      return handler.next(err);
    }

    // Skip if this is already a refresh request that failed
    if (err.requestOptions.path == ApiEndpoints.authRefresh) {
      _log('!!! Refresh token request failed, logging out');
      await _handleAuthFailure();
      return handler.next(err);
    }

    _log('!!! 401 received for ${err.requestOptions.path}, attempting refresh');

    // Try to refresh the token
    final newAccessToken = await _refreshAccessToken();

    if (newAccessToken == null) {
      // Refresh failed, propagate the original error
      return handler.next(err);
    }

    // Retry the original request with the new token
    try {
      final retryResponse = await _retryRequest(err.requestOptions, newAccessToken);
      return handler.resolve(retryResponse);
    } on DioException catch (retryError) {
      return handler.next(retryError);
    }
  }

  /// Checks if the given path is a public route that doesn't require authentication.
  bool _isPublicRoute(String path) {
    return _publicRoutes.any((route) => path.endsWith(route));
  }

  /// Attempts to refresh the access token.
  ///
  /// Returns the new access token if successful, null otherwise.
  /// Uses a completer to coordinate multiple requests waiting for refresh.
  Future<String?> _refreshAccessToken() async {
    // If already refreshing, wait for the ongoing refresh to complete
    if (_isRefreshing) {
      _log('>>> Waiting for ongoing token refresh...');
      return _refreshCompleter?.future;
    }

    _isRefreshing = true;
    _refreshCompleter = Completer<String?>();

    try {
      final refreshToken = await getRefreshToken();

      if (refreshToken == null || refreshToken.isEmpty) {
        _log('!!! No refresh token available, logging out');
        await _handleAuthFailure();
        _refreshCompleter?.complete(null);
        return null;
      }

      _log('>>> Refreshing access token...');

      // Use a separate Dio instance to avoid interceptor loops
      final refreshDio = Dio(
        BaseOptions(
          baseUrl: baseUrl,
          headers: {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
          },
          connectTimeout: const Duration(seconds: 10),
          receiveTimeout: const Duration(seconds: 10),
        ),
      );

      final response = await refreshDio.post<Map<String, dynamic>>(
        ApiEndpoints.authRefresh,
        data: {'refresh_token': refreshToken},
      );

      if (response.statusCode == 200 && response.data != null) {
        final newAccessToken = response.data!['access_token'] as String;
        final newRefreshToken =
            response.data!['refresh_token'] as String? ?? refreshToken;

        await saveTokens(
          accessToken: newAccessToken,
          refreshToken: newRefreshToken,
        );

        _log('<<< Token refresh successful');
        _refreshCompleter?.complete(newAccessToken);
        return newAccessToken;
      } else {
        _log('!!! Token refresh failed with status ${response.statusCode}');
        await _handleAuthFailure();
        _refreshCompleter?.complete(null);
        return null;
      }
    } on DioException catch (e) {
      _log('!!! Token refresh error: ${e.message}');
      await _handleAuthFailure();
      _refreshCompleter?.complete(null);
      return null;
    } finally {
      _isRefreshing = false;
      _refreshCompleter = null;
    }
  }

  /// Retries the original request with a new access token.
  Future<Response<dynamic>> _retryRequest(
    RequestOptions originalRequest,
    String newAccessToken,
  ) async {
    _log('>>> Retrying ${originalRequest.method} ${originalRequest.path}');

    // Create a separate Dio instance for retry to avoid interceptor loops
    final retryDio = Dio(
      BaseOptions(
        baseUrl: baseUrl,
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
        },
        connectTimeout: originalRequest.connectTimeout,
        receiveTimeout: originalRequest.receiveTimeout,
        sendTimeout: originalRequest.sendTimeout,
      ),
    );

    final options = Options(
      method: originalRequest.method,
      headers: {
        ...originalRequest.headers,
        'Authorization': 'Bearer $newAccessToken',
      },
      responseType: originalRequest.responseType,
      contentType: originalRequest.contentType,
      validateStatus: originalRequest.validateStatus,
      receiveDataWhenStatusError: originalRequest.receiveDataWhenStatusError,
      followRedirects: originalRequest.followRedirects,
      maxRedirects: originalRequest.maxRedirects,
      extra: originalRequest.extra,
    );

    return retryDio.request(
      originalRequest.path,
      data: originalRequest.data,
      queryParameters: originalRequest.queryParameters,
      options: options,
    );
  }

  /// Handles authentication failure by clearing tokens and triggering logout.
  Future<void> _handleAuthFailure() async {
    _log('!!! Authentication failed, triggering logout');
    await onAuthFailure();
  }

  /// Logs messages in debug mode only.
  void _log(String message) {
    if (kDebugMode) {
      developer.log(message, name: 'AuthInterceptor');
    }
  }
}
