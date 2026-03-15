import '../../../core/network/api_client.dart';
import '../../../core/network/api_endpoints.dart';
import 'models/period_response.dart';

/// Repository for period operations.
///
/// Handles all API calls for periods including CRUD operations.
class PeriodRepository {
  /// Creates a new [PeriodRepository] with the given [ApiClient].
  const PeriodRepository(this._apiClient);

  final ApiClient _apiClient;

  /// Fetches periods within a date range.
  ///
  /// Returns a list of [PeriodResponse] for periods that fall within
  /// the specified date range. This is the primary method for calendar views.
  ///
  /// Throws [DioException] on network or API errors.
  Future<List<PeriodResponse>> getPeriodsInRange({
    required DateTime startDate,
    required DateTime endDate,
  }) async {
    final response = await _apiClient.get<Map<String, dynamic>>(
      ApiEndpoints.periodsRange,
      queryParameters: {
        'start_date': _formatDate(startDate),
        'end_date': _formatDate(endDate),
      },
    );

    final data = response.data!;
    final items = data['items'] as List<dynamic>? ?? [];

    return items
        .map((item) => PeriodResponse.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  /// Fetches all periods with optional pagination and filters.
  ///
  /// Returns a list of [PeriodResponse].
  ///
  /// - [category]: Filter by period category (e.g., 'school_holidays').
  /// - [visibility]: Filter by visibility ('private' or 'shared').
  ///
  /// Throws [DioException] on network or API errors.
  Future<List<PeriodResponse>> getPeriods({
    int page = 1,
    int limit = 50,
    String? category,
    String? visibility,
  }) async {
    final response = await _apiClient.get<Map<String, dynamic>>(
      ApiEndpoints.periods,
      queryParameters: {
        'page': page,
        'limit': limit,
        if (category != null) 'category': category,
        if (visibility != null) 'visibility': visibility,
      },
    );

    final data = response.data!;
    final items = data['items'] as List<dynamic>? ?? [];

    return items
        .map((item) => PeriodResponse.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  /// Fetches a single period by its ID.
  ///
  /// Returns the [PeriodResponse] for the period.
  ///
  /// Throws [DioException] on network or API errors.
  Future<PeriodResponse> getPeriod(String id) async {
    final response = await _apiClient.get<Map<String, dynamic>>(
      ApiEndpoints.period(id),
    );

    return PeriodResponse.fromJson(response.data!);
  }

  /// Creates a new period.
  ///
  /// Returns the created [PeriodResponse].
  ///
  /// Throws [DioException] on network or API errors.
  Future<PeriodResponse> createPeriod(PeriodCreate period) async {
    final response = await _apiClient.post<Map<String, dynamic>>(
      ApiEndpoints.periods,
      data: period.toJson(),
    );

    return PeriodResponse.fromJson(response.data!);
  }

  /// Updates an existing period.
  ///
  /// Returns the updated [PeriodResponse].
  ///
  /// Throws [DioException] on network or API errors.
  Future<PeriodResponse> updatePeriod(String id, PeriodUpdate update) async {
    final response = await _apiClient.patch<Map<String, dynamic>>(
      ApiEndpoints.period(id),
      data: update.toJson(),
    );

    return PeriodResponse.fromJson(response.data!);
  }

  /// Deletes a period (soft delete).
  ///
  /// Throws [DioException] on network or API errors.
  Future<void> deletePeriod(String id) async {
    await _apiClient.delete(
      ApiEndpoints.period(id),
    );
  }

  /// Format DateTime to YYYY-MM-DD string for API.
  String _formatDate(DateTime date) {
    return '${date.year}-${date.month.toString().padLeft(2, '0')}-${date.day.toString().padLeft(2, '0')}';
  }
}
