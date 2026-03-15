import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import 'event_repository.dart';
import 'models/event_response.dart';

/// Provider for the [EventRepository].
///
/// Uses the [ApiClient] to make HTTP requests.
final eventRepositoryProvider = Provider<EventRepository>((ref) {
  final apiClient = ref.watch(apiClientProvider);
  return EventRepository(apiClient);
});

/// Represents a date range for querying events.
///
/// Used as the parameter for [eventsProvider] to enable caching.
class DateRange {
  /// Creates a new [DateRange].
  const DateRange({
    required this.start,
    required this.end,
  });

  /// Start of the date range (inclusive).
  final DateTime start;

  /// End of the date range (inclusive).
  final DateTime end;

  /// Creates a [DateRange] for a specific month.
  factory DateRange.forMonth(DateTime date) {
    final start = DateTime(date.year, date.month, 1);
    final end = DateTime(date.year, date.month + 1, 0, 23, 59, 59);
    return DateRange(start: start, end: end);
  }

  /// Creates a [DateRange] for a specific week.
  factory DateRange.forWeek(DateTime date) {
    // Find the Monday of the week
    final weekday = date.weekday;
    final start = date.subtract(Duration(days: weekday - 1));
    final normalizedStart = DateTime(start.year, start.month, start.day);
    final end = normalizedStart
        .add(const Duration(days: 6, hours: 23, minutes: 59, seconds: 59));
    return DateRange(start: normalizedStart, end: end);
  }

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;
    return other is DateRange &&
        other.start.year == start.year &&
        other.start.month == start.month &&
        other.start.day == start.day &&
        other.end.year == end.year &&
        other.end.month == end.month &&
        other.end.day == end.day;
  }

  @override
  int get hashCode {
    return Object.hash(
      start.year,
      start.month,
      start.day,
      end.year,
      end.month,
      end.day,
    );
  }

  @override
  String toString() {
    return 'DateRange(start: $start, end: $end)';
  }
}

/// Provider for fetching events within a date range.
///
/// Returns an [AsyncValue] containing a list of [EventResponse].
///
/// Usage:
/// ```dart
/// final events = ref.watch(eventsProvider(DateRange.forMonth(DateTime.now())));
/// events.when(
///   data: (events) => // render events,
///   loading: () => CircularProgressIndicator(),
///   error: (error, stack) => Text('Error: $error'),
/// );
/// ```
final eventsProvider =
    FutureProvider.family<List<EventResponse>, DateRange>((ref, dateRange) async {
  final repository = ref.watch(eventRepositoryProvider);
  return repository.getEventsInRange(
    startDate: dateRange.start,
    endDate: dateRange.end,
  );
});

/// Provider for fetching a single event by ID.
///
/// Returns an [AsyncValue] containing an [EventResponse].
///
/// Usage:
/// ```dart
/// final event = ref.watch(eventDetailProvider('event-uuid'));
/// event.when(
///   data: (event) => // render event details,
///   loading: () => CircularProgressIndicator(),
///   error: (error, stack) => Text('Error: $error'),
/// );
/// ```
final eventDetailProvider =
    FutureProvider.family<EventResponse, String>((ref, eventId) async {
  final repository = ref.watch(eventRepositoryProvider);
  return repository.getEvent(eventId);
});

/// Provider for invalidating events cache.
///
/// Call this after creating, updating, or deleting an event to refresh
/// the events list.
///
/// Usage:
/// ```dart
/// ref.invalidate(eventsProvider(dateRange));
/// ```
///
/// Or to invalidate all events:
/// ```dart
/// ref.invalidate(eventsProvider);
/// ```
