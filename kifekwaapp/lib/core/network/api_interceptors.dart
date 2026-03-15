import 'dart:developer' as developer;

import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';

/// Custom exception for API errors with structured error information.
class ApiException implements Exception {
  final String message;
  final int? statusCode;
  final dynamic data;

  const ApiException({
    required this.message,
    this.statusCode,
    this.data,
  });

  @override
  String toString() => 'ApiException: $message (status: $statusCode)';
}

/// List of sensitive field names that should be redacted in logs.
const _sensitiveFields = [
  'password',
  'passwd',
  'pwd',
  'token',
  'access_token',
  'refresh_token',
  'secret',
  'api_key',
  'apikey',
  'authorization',
  'auth',
  'credential',
  'credentials',
  'recovery_code',
  'recovery',
  'bearer',
];

/// Sanitizes data by redacting sensitive fields.
///
/// Recursively traverses Maps and Lists, replacing values of sensitive
/// keys with '[REDACTED]'.
dynamic _sanitizeData(dynamic data) {
  if (data == null) return null;

  if (data is Map) {
    return data.map((key, value) {
      final keyLower = key.toString().toLowerCase();
      // Check if key contains any sensitive field name
      final isSensitive = _sensitiveFields.any(
        (field) => keyLower.contains(field),
      );
      if (isSensitive && value != null) {
        return MapEntry(key, '[REDACTED]');
      }
      return MapEntry(key, _sanitizeData(value));
    });
  }

  if (data is List) {
    return data.map(_sanitizeData).toList();
  }

  return data;
}

/// Interceptor for logging HTTP requests and responses.
///
/// Only logs in debug mode to avoid performance overhead in release builds.
/// Sensitive data (passwords, tokens, etc.) is automatically redacted.
class LoggingInterceptor extends Interceptor {
  @override
  void onRequest(RequestOptions options, RequestInterceptorHandler handler) {
    if (kDebugMode) {
      developer.log(
        '>>> ${options.method} ${options.uri}',
        name: 'HTTP',
      );
      if (options.data != null) {
        final sanitizedBody = _sanitizeData(options.data);
        developer.log(
          '>>> Body: $sanitizedBody',
          name: 'HTTP',
        );
      }
    }
    handler.next(options);
  }

  @override
  void onResponse(Response response, ResponseInterceptorHandler handler) {
    if (kDebugMode) {
      developer.log(
        '<<< ${response.statusCode} ${response.requestOptions.uri}',
        name: 'HTTP',
      );
      if (response.data != null) {
        final sanitizedBody = _sanitizeData(response.data);
        developer.log(
          '<<< Body: $sanitizedBody',
          name: 'HTTP',
        );
      }
    }
    handler.next(response);
  }

  @override
  void onError(DioException err, ErrorInterceptorHandler handler) {
    if (kDebugMode) {
      developer.log(
        '!!! ${err.response?.statusCode ?? 'NO_STATUS'} ${err.requestOptions.uri}',
        name: 'HTTP',
        error: err.message,
      );
      if (err.response?.data != null) {
        final sanitizedBody = _sanitizeData(err.response!.data);
        developer.log(
          '!!! Body: $sanitizedBody',
          name: 'HTTP',
        );
      }
    }
    handler.next(err);
  }
}

/// Interceptor for handling and transforming API errors.
///
/// Provides consistent error handling across all API calls by:
/// - Extracting error messages from API responses
/// - Mapping HTTP status codes to user-friendly messages
/// - Handling network connectivity issues
class ErrorInterceptor extends Interceptor {
  @override
  void onError(DioException err, ErrorInterceptorHandler handler) {
    final response = err.response;
    String message;
    int? statusCode = response?.statusCode;

    // Extract error message from response if available
    if (response?.data != null) {
      final data = response!.data;
      if (data is Map<String, dynamic>) {
        // Handle structured error response from API
        message = _extractErrorMessage(data);
      } else {
        message = _getDefaultMessage(err);
      }
    } else {
      message = _getDefaultMessage(err);
    }

    // Create a new DioException with the extracted message
    final apiException = DioException(
      requestOptions: err.requestOptions,
      response: err.response,
      type: err.type,
      error: ApiException(
        message: message,
        statusCode: statusCode,
        data: response?.data,
      ),
    );

    handler.next(apiException);
  }

  /// Extract error message from API response data.
  String _extractErrorMessage(Map<String, dynamic> data) {
    // Handle FastAPI/Pydantic validation errors
    if (data.containsKey('detail')) {
      final detail = data['detail'];
      if (detail is String) {
        return detail;
      }
      if (detail is Map<String, dynamic>) {
        // Handle structured validation error
        if (detail.containsKey('message')) {
          return detail['message'] as String;
        }
        if (detail.containsKey('reason')) {
          return detail['reason'] as String;
        }
      }
      if (detail is List) {
        // Handle Pydantic validation error list
        final messages = detail
            .map((e) => e is Map ? (e['msg'] ?? e['message'] ?? '') : '')
            .where((msg) => msg.toString().isNotEmpty)
            .join(', ');
        if (messages.isNotEmpty) return messages;
      }
    }

    // Handle simple message field
    if (data.containsKey('message')) {
      return data['message'] as String;
    }

    // Handle error field
    if (data.containsKey('error')) {
      return data['error'] as String;
    }

    return 'Une erreur inattendue s\'est produite';
  }

  /// Get default error message based on DioException type.
  String _getDefaultMessage(DioException err) {
    switch (err.type) {
      case DioExceptionType.connectionTimeout:
        return 'Délai de connexion dépassé';
      case DioExceptionType.sendTimeout:
        return 'Délai d\'envoi dépassé';
      case DioExceptionType.receiveTimeout:
        return 'Délai de réception dépassé';
      case DioExceptionType.badCertificate:
        return 'Certificat SSL invalide';
      case DioExceptionType.badResponse:
        return _getStatusCodeMessage(err.response?.statusCode);
      case DioExceptionType.cancel:
        return 'Requête annulée';
      case DioExceptionType.connectionError:
        return 'Erreur de connexion. Vérifiez votre connexion internet.';
      case DioExceptionType.unknown:
        return 'Une erreur réseau s\'est produite';
    }
  }

  /// Get user-friendly message for HTTP status codes.
  String _getStatusCodeMessage(int? statusCode) {
    switch (statusCode) {
      case 400:
        return 'Requête invalide';
      case 401:
        return 'Non autorisé. Veuillez vous reconnecter.';
      case 403:
        return 'Accès refusé';
      case 404:
        return 'Ressource non trouvée';
      case 409:
        return 'Conflit avec l\'état actuel';
      case 422:
        return 'Données invalides';
      case 429:
        return 'Trop de requêtes. Veuillez réessayer plus tard.';
      case 500:
        return 'Erreur serveur interne';
      case 502:
        return 'Serveur temporairement indisponible';
      case 503:
        return 'Service indisponible';
      case 504:
        return 'Délai d\'attente du serveur dépassé';
      default:
        return 'Erreur inattendue (code: $statusCode)';
    }
  }
}
