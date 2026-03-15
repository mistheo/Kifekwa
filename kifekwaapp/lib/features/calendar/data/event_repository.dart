import '../../../core/network/api_client.dart';
import '../../../core/network/api_endpoints.dart';
import 'models/event_response.dart';

/// Repository for event operations.
///
/// Handles all API calls for events including CRUD operations,
/// invitations, and responses.
class EventRepository {
  /// Creates a new [EventRepository] with the given [ApiClient].
  const EventRepository(this._apiClient);

  final ApiClient _apiClient;

  /// Fetches events within a date range.
  ///
  /// Returns a list of [EventResponse] for events that fall within
  /// the specified date range.
  ///
  /// Throws [DioException] on network or API errors.
  Future<List<EventResponse>> getEventsInRange({
    required DateTime startDate,
    required DateTime endDate,
  }) async {
    final response = await _apiClient.get<Map<String, dynamic>>(
      ApiEndpoints.eventsRange,
      queryParameters: {
        'start_date': startDate.toUtc().toIso8601String(),
        'end_date': endDate.toUtc().toIso8601String(),
      },
    );

    final data = response.data!;
    final items = data['items'] as List<dynamic>? ?? [];

    return items
        .map((item) => EventResponse.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  /// Fetches all events with optional pagination.
  ///
  /// Returns a list of [EventResponse].
  ///
  /// Throws [DioException] on network or API errors.
  Future<List<EventResponse>> getEvents({
    int page = 1,
    int limit = 50,
    String? groupId,
  }) async {
    final response = await _apiClient.get<Map<String, dynamic>>(
      ApiEndpoints.events,
      queryParameters: {
        'page': page,
        'limit': limit,
        if (groupId != null) 'group_id': groupId,
      },
    );

    final data = response.data!;
    final items = data['items'] as List<dynamic>? ?? [];

    return items
        .map((item) => EventResponse.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  /// Fetches a single event by its ID.
  ///
  /// Returns the [EventResponse] for the event.
  ///
  /// Throws [DioException] on network or API errors.
  Future<EventResponse> getEvent(String id) async {
    final response = await _apiClient.get<Map<String, dynamic>>(
      ApiEndpoints.event(id),
    );

    return EventResponse.fromJson(response.data!);
  }

  /// Creates a new event.
  ///
  /// Returns the created [EventResponse].
  ///
  /// Throws [DioException] on network or API errors.
  Future<EventResponse> createEvent(EventCreate event) async {
    final response = await _apiClient.post<Map<String, dynamic>>(
      ApiEndpoints.events,
      data: event.toJson(),
    );

    return EventResponse.fromJson(response.data!);
  }

  /// Updates an existing event.
  ///
  /// Returns the updated [EventResponse].
  ///
  /// Throws [DioException] on network or API errors.
  Future<EventResponse> updateEvent(String id, EventUpdate update) async {
    final response = await _apiClient.patch<Map<String, dynamic>>(
      ApiEndpoints.event(id),
      data: update.toJson(),
    );

    return EventResponse.fromJson(response.data!);
  }

  /// Deletes an event (soft delete).
  ///
  /// Throws [DioException] on network or API errors.
  Future<void> deleteEvent(String id) async {
    await _apiClient.delete(
      ApiEndpoints.event(id),
    );
  }

  /// Invites users and/or groups to an event.
  ///
  /// At least one of [userIds] or [groupIds] should be provided.
  ///
  /// Throws [DioException] on network or API errors.
  Future<void> inviteToEvent(
    String id, {
    List<String>? userIds,
    List<String>? groupIds,
  }) async {
    await _apiClient.post(
      ApiEndpoints.eventInvite(id),
      data: {
        if (userIds != null && userIds.isNotEmpty) 'user_ids': userIds,
        if (groupIds != null && groupIds.isNotEmpty) 'group_ids': groupIds,
      },
    );
  }

  /// Responds to an event invitation.
  ///
  /// [response] must be one of: "accept", "decline", "maybe".
  ///
  /// Throws [DioException] on network or API errors.
  Future<void> respondToEvent(String id, String response) async {
    await _apiClient.post(
      ApiEndpoints.eventRespond(id),
      data: {
        'response': response,
      },
    );
  }
}
