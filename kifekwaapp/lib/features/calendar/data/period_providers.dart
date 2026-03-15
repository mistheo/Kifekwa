import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import 'event_providers.dart';
import 'models/period_response.dart';
import 'period_repository.dart';

/// Provider for the [PeriodRepository].
///
/// Uses the [ApiClient] to make HTTP requests.
final periodRepositoryProvider = Provider<PeriodRepository>((ref) {
  final apiClient = ref.watch(apiClientProvider);
  return PeriodRepository(apiClient);
});

/// Provider for fetching periods within a date range.
///
/// Returns an [AsyncValue] containing a list of [PeriodResponse].
/// Uses the same [DateRange] class as events for consistency.
///
/// Usage:
/// ```dart
/// final periods = ref.watch(periodsProvider(DateRange.forMonth(DateTime.now())));
/// periods.when(
///   data: (periods) => // render periods,
///   loading: () => CircularProgressIndicator(),
///   error: (error, stack) => Text('Error: $error'),
/// );
/// ```
final periodsProvider =
    FutureProvider.family<List<PeriodResponse>, DateRange>((ref, dateRange) async {
  final repository = ref.watch(periodRepositoryProvider);
  return repository.getPeriodsInRange(
    startDate: dateRange.start,
    endDate: dateRange.end,
  );
});

/// Provider for fetching a single period by ID.
///
/// Returns an [AsyncValue] containing a [PeriodResponse].
///
/// Usage:
/// ```dart
/// final period = ref.watch(periodDetailProvider('period-uuid'));
/// period.when(
///   data: (period) => // render period details,
///   loading: () => CircularProgressIndicator(),
///   error: (error, stack) => Text('Error: $error'),
/// );
/// ```
final periodDetailProvider =
    FutureProvider.family<PeriodResponse, String>((ref, periodId) async {
  final repository = ref.watch(periodRepositoryProvider);
  return repository.getPeriod(periodId);
});

/// Provider for invalidating periods cache.
///
/// Call this after creating, updating, or deleting a period to refresh
/// the periods list.
///
/// Usage:
/// ```dart
/// ref.invalidate(periodsProvider(dateRange));
/// ```
///
/// Or to invalidate all periods:
/// ```dart
/// ref.invalidate(periodsProvider);
/// ```
