import 'dart:ui';

import '../../domain/calendar_item.dart';
import 'notif_rule.dart';
import 'recurrence_rule.dart';

/// Status of an event.
enum EventStatus {
  /// Event is confirmed and will take place.
  confirmed,

  /// Event is tentatively scheduled, pending confirmation.
  tentative,

  /// Event has been cancelled.
  cancelled;

  /// Creates an [EventStatus] from a JSON string value.
  static EventStatus fromJson(String value) {
    return EventStatus.values.firstWhere(
      (e) => e.name == value,
      orElse: () => EventStatus.confirmed,
    );
  }

  /// Converts to JSON string value.
  String toJson() => name;
}

/// Response DTO for an event from the API.
///
/// Contains all event fields plus metadata fields from the database.
class EventResponse {
  /// Creates a new [EventResponse].
  const EventResponse({
    required this.id,
    required this.title,
    required this.description,
    required this.startDatetime,
    required this.endDatetime,
    required this.allDay,
    required this.location,
    required this.color,
    required this.recurrence,
    required this.invitedUsers,
    required this.invitedGroups,
    required this.notificationRules,
    required this.status,
    required this.createdAt,
    required this.updatedAt,
    this.ownerId,
  });

  /// Event's unique identifier (public_id as UUID string).
  final String id;

  /// Event title.
  final String title;

  /// Event description.
  final String description;

  /// Event start date and time (UTC).
  final DateTime startDatetime;

  /// Event end date and time (UTC).
  final DateTime endDatetime;

  /// Whether this is an all-day event.
  final bool allDay;

  /// Event location.
  final String location;

  /// Event color in hex format (#RRGGBB).
  final String color;

  /// Recurrence configuration if any.
  final RecurrenceRule? recurrence;

  /// List of invited user public_ids.
  final List<String> invitedUsers;

  /// List of invited group public_ids.
  final List<String> invitedGroups;

  /// Notification rules for this event.
  final List<NotifRule> notificationRules;

  /// Event status.
  final EventStatus status;

  /// Event creation timestamp.
  final DateTime createdAt;

  /// Event last update timestamp.
  final DateTime updatedAt;

  /// Public ID of the event owner.
  final String? ownerId;

  /// Creates an [EventResponse] from a JSON map.
  factory EventResponse.fromJson(Map<String, dynamic> json) {
    // Handle both 'id' and 'public_id' field names
    final id = (json['id'] ?? json['public_id']) as String?;
    if (id == null) {
      throw FormatException('Event must have an id field');
    }

    // Handle date parsing safely
    final startDatetimeStr = json['start_datetime'] as String?;
    final endDatetimeStr = json['end_datetime'] as String?;
    if (startDatetimeStr == null || endDatetimeStr == null) {
      throw FormatException('Event must have start_datetime and end_datetime');
    }

    // Handle created_at/updated_at which may be null for some responses
    final createdAtStr = json['created_at'] as String?;
    final updatedAtStr = json['updated_at'] as String?;

    return EventResponse(
      id: id,
      title: json['title'] as String? ?? '',
      description: json['description'] as String? ?? '',
      startDatetime: DateTime.parse(startDatetimeStr),
      endDatetime: DateTime.parse(endDatetimeStr),
      allDay: json['all_day'] as bool? ?? false,
      location: json['location'] as String? ?? '',
      color: json['color'] as String? ?? '#A8D8EA',
      recurrence: json['recurrence'] != null
          ? RecurrenceRule.fromJson(json['recurrence'] as Map<String, dynamic>)
          : null,
      invitedUsers: (json['invited_users'] as List<dynamic>?)
              ?.map((e) => e as String)
              .toList() ??
          [],
      invitedGroups: (json['invited_groups'] as List<dynamic>?)
              ?.map((e) => e as String)
              .toList() ??
          [],
      notificationRules: (json['notification_rules'] as List<dynamic>?)
              ?.map((e) => NotifRule.fromJson(e as Map<String, dynamic>))
              .toList() ??
          [],
      status: EventStatus.fromJson(json['status'] as String? ?? 'confirmed'),
      createdAt: createdAtStr != null
          ? DateTime.parse(createdAtStr)
          : DateTime.now(),
      updatedAt: updatedAtStr != null
          ? DateTime.parse(updatedAtStr)
          : DateTime.now(),
      ownerId: json['owner_id'] as String?,
    );
  }

  /// Converts this [EventResponse] to a JSON map.
  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'title': title,
      'description': description,
      'start_datetime': startDatetime.toUtc().toIso8601String(),
      'end_datetime': endDatetime.toUtc().toIso8601String(),
      'all_day': allDay,
      'location': location,
      'color': color,
      'recurrence': recurrence?.toJson(),
      'invited_users': invitedUsers,
      'invited_groups': invitedGroups,
      'notification_rules': notificationRules.map((r) => r.toJson()).toList(),
      'status': status.toJson(),
      'created_at': createdAt.toUtc().toIso8601String(),
      'updated_at': updatedAt.toUtc().toIso8601String(),
      if (ownerId != null) 'owner_id': ownerId,
    };
  }

  @override
  String toString() {
    return 'EventResponse(id: $id, title: $title, '
        'startDatetime: $startDatetime, status: $status)';
  }

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;
    return other is EventResponse && other.id == id;
  }

  @override
  int get hashCode => id.hashCode;
}

/// Request DTO for creating a new event.
class EventCreate {
  /// Creates a new [EventCreate].
  const EventCreate({
    required this.title,
    required this.startDatetime,
    required this.endDatetime,
    this.description = '',
    this.allDay = false,
    this.location = '',
    this.color = '#A8D8EA',
    this.recurrence,
    this.invitedUsers = const [],
    this.invitedGroups = const [],
    this.notificationRules = const [],
    this.status = EventStatus.confirmed,
  });

  /// Event title. Required, 1-200 characters.
  final String title;

  /// Event description.
  final String description;

  /// Event start date and time.
  final DateTime startDatetime;

  /// Event end date and time. Must be after start_datetime.
  final DateTime endDatetime;

  /// Whether this is an all-day event.
  final bool allDay;

  /// Event location (free text).
  final String location;

  /// Event color in hex format (#RRGGBB).
  final String color;

  /// Recurrence configuration. Null for one-time events.
  final RecurrenceRule? recurrence;

  /// List of invited user public_ids.
  final List<String> invitedUsers;

  /// List of invited group public_ids.
  final List<String> invitedGroups;

  /// Notification rules for this event.
  final List<NotifRule> notificationRules;

  /// Event status.
  final EventStatus status;

  /// Converts this [EventCreate] to a JSON map for the API.
  Map<String, dynamic> toJson() {
    return {
      'title': title,
      'description': description,
      'start_datetime': startDatetime.toUtc().toIso8601String(),
      'end_datetime': endDatetime.toUtc().toIso8601String(),
      'all_day': allDay,
      'location': location,
      'color': color,
      if (recurrence != null) 'recurrence': recurrence!.toJson(),
      'invited_users': invitedUsers,
      'invited_groups': invitedGroups,
      'notification_rules': notificationRules.map((r) => r.toJson()).toList(),
      'status': status.toJson(),
    };
  }

  /// Creates a copy of this [EventCreate] with the given fields replaced.
  EventCreate copyWith({
    String? title,
    String? description,
    DateTime? startDatetime,
    DateTime? endDatetime,
    bool? allDay,
    String? location,
    String? color,
    RecurrenceRule? recurrence,
    List<String>? invitedUsers,
    List<String>? invitedGroups,
    List<NotifRule>? notificationRules,
    EventStatus? status,
  }) {
    return EventCreate(
      title: title ?? this.title,
      description: description ?? this.description,
      startDatetime: startDatetime ?? this.startDatetime,
      endDatetime: endDatetime ?? this.endDatetime,
      allDay: allDay ?? this.allDay,
      location: location ?? this.location,
      color: color ?? this.color,
      recurrence: recurrence ?? this.recurrence,
      invitedUsers: invitedUsers ?? this.invitedUsers,
      invitedGroups: invitedGroups ?? this.invitedGroups,
      notificationRules: notificationRules ?? this.notificationRules,
      status: status ?? this.status,
    );
  }
}

/// Request DTO for updating an existing event.
///
/// All fields are optional - only provided fields will be updated.
class EventUpdate {
  /// Creates a new [EventUpdate].
  const EventUpdate({
    this.title,
    this.description,
    this.startDatetime,
    this.endDatetime,
    this.allDay,
    this.location,
    this.color,
    this.recurrence,
    this.invitedUsers,
    this.invitedGroups,
    this.notificationRules,
    this.status,
  });

  /// Event title.
  final String? title;

  /// Event description.
  final String? description;

  /// Event start date and time.
  final DateTime? startDatetime;

  /// Event end date and time.
  final DateTime? endDatetime;

  /// Whether this is an all-day event.
  final bool? allDay;

  /// Event location.
  final String? location;

  /// Event color in hex format.
  final String? color;

  /// Recurrence configuration.
  final RecurrenceRule? recurrence;

  /// List of invited user public_ids.
  final List<String>? invitedUsers;

  /// List of invited group public_ids.
  final List<String>? invitedGroups;

  /// Notification rules for this event.
  final List<NotifRule>? notificationRules;

  /// Event status.
  final EventStatus? status;

  /// Converts this [EventUpdate] to a JSON map for the API.
  ///
  /// Only includes non-null fields.
  Map<String, dynamic> toJson() {
    return {
      if (title != null) 'title': title,
      if (description != null) 'description': description,
      if (startDatetime != null)
        'start_datetime': startDatetime!.toUtc().toIso8601String(),
      if (endDatetime != null)
        'end_datetime': endDatetime!.toUtc().toIso8601String(),
      if (allDay != null) 'all_day': allDay,
      if (location != null) 'location': location,
      if (color != null) 'color': color,
      if (recurrence != null) 'recurrence': recurrence!.toJson(),
      if (invitedUsers != null) 'invited_users': invitedUsers,
      if (invitedGroups != null) 'invited_groups': invitedGroups,
      if (notificationRules != null)
        'notification_rules':
            notificationRules!.map((r) => r.toJson()).toList(),
      if (status != null) 'status': status!.toJson(),
    };
  }

  /// Creates a copy of this [EventUpdate] with the given fields replaced.
  EventUpdate copyWith({
    String? title,
    String? description,
    DateTime? startDatetime,
    DateTime? endDatetime,
    bool? allDay,
    String? location,
    String? color,
    RecurrenceRule? recurrence,
    List<String>? invitedUsers,
    List<String>? invitedGroups,
    List<NotifRule>? notificationRules,
    EventStatus? status,
  }) {
    return EventUpdate(
      title: title ?? this.title,
      description: description ?? this.description,
      startDatetime: startDatetime ?? this.startDatetime,
      endDatetime: endDatetime ?? this.endDatetime,
      allDay: allDay ?? this.allDay,
      location: location ?? this.location,
      color: color ?? this.color,
      recurrence: recurrence ?? this.recurrence,
      invitedUsers: invitedUsers ?? this.invitedUsers,
      invitedGroups: invitedGroups ?? this.invitedGroups,
      notificationRules: notificationRules ?? this.notificationRules,
      status: status ?? this.status,
    );
  }
}

/// Extension to convert [EventResponse] to [EventItem] for UI display.
extension EventResponseToEventItem on EventResponse {
  /// Converts this [EventResponse] to an [EventItem] for calendar display.
  EventItem toEventItem() {
    // Parse hex color to Color
    final colorValue =
        int.parse(color.substring(1), radix: 16) + 0xFF000000;

    return EventItem(
      id: id,
      title: title,
      startDateTime: startDatetime.toLocal(),
      endDateTime: endDatetime.toLocal(),
      color: Color(colorValue),
      location: location.isEmpty ? null : location,
      isRecurring: recurrence != null,
      isAllDay: allDay,
    );
  }
}
