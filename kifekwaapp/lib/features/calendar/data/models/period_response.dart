import 'dart:ui';

import '../../domain/calendar_item.dart';
import 'recurrence_rule.dart';

/// Visibility setting for periods.
enum PeriodVisibility {
  /// Period is only visible to the owner.
  private,

  /// Period is shared with selected groups.
  shared;

  /// Creates a [PeriodVisibility] from a JSON string value.
  static PeriodVisibility fromJson(String value) {
    return PeriodVisibility.values.firstWhere(
      (e) => e.name == value,
      orElse: () => PeriodVisibility.private,
    );
  }

  /// Converts to JSON string value.
  String toJson() => name;
}

/// Extension to add JSON serialization to [PeriodCategory].
extension PeriodCategoryJson on PeriodCategory {
  /// Creates a [PeriodCategory] from a JSON string value (snake_case).
  static PeriodCategory fromJson(String value) {
    switch (value) {
      case 'school_holidays':
        return PeriodCategory.schoolHolidays;
      case 'public_holidays':
        return PeriodCategory.publicHolidays;
      case 'work_sprint':
        return PeriodCategory.workSprint;
      case 'exams':
        return PeriodCategory.exams;
      case 'travel':
        return PeriodCategory.travel;
      case 'custom':
      default:
        return PeriodCategory.custom;
    }
  }

  /// Converts to JSON string value (snake_case for API).
  String toJson() {
    switch (this) {
      case PeriodCategory.schoolHolidays:
        return 'school_holidays';
      case PeriodCategory.publicHolidays:
        return 'public_holidays';
      case PeriodCategory.workSprint:
        return 'work_sprint';
      case PeriodCategory.exams:
        return 'exams';
      case PeriodCategory.travel:
        return 'travel';
      case PeriodCategory.custom:
        return 'custom';
    }
  }
}

/// Response DTO for a period from the API.
///
/// Contains all period fields plus metadata fields from the database.
class PeriodResponse {
  /// Creates a new [PeriodResponse].
  const PeriodResponse({
    required this.id,
    required this.title,
    required this.description,
    required this.startDate,
    required this.endDate,
    required this.color,
    required this.category,
    required this.visibility,
    required this.sharedWithGroups,
    required this.recurrence,
    required this.createdAt,
    required this.updatedAt,
    this.ownerId,
  });

  /// Period's unique identifier (public_id as UUID string).
  final String id;

  /// Period title.
  final String title;

  /// Period description.
  final String description;

  /// Period start date (date only, no time).
  final DateTime startDate;

  /// Period end date (date only, no time, inclusive).
  final DateTime endDate;

  /// Period color in hex format (#RRGGBB).
  final String color;

  /// Period category.
  final PeriodCategory category;

  /// Visibility setting (private or shared).
  final PeriodVisibility visibility;

  /// List of group public_ids this period is shared with.
  final List<String> sharedWithGroups;

  /// Recurrence configuration if any (yearly recurrence for periods).
  final RecurrenceRule? recurrence;

  /// Period creation timestamp.
  final DateTime createdAt;

  /// Period last update timestamp.
  final DateTime updatedAt;

  /// Public ID of the period owner.
  final String? ownerId;

  /// Creates a [PeriodResponse] from a JSON map.
  factory PeriodResponse.fromJson(Map<String, dynamic> json) {
    // Handle both 'id' and 'public_id' field names
    final id = (json['id'] ?? json['public_id']) as String?;
    if (id == null) {
      throw FormatException('Period must have an id field');
    }

    // Handle date parsing safely (YYYY-MM-DD format)
    final startDateStr = json['start_date'] as String?;
    final endDateStr = json['end_date'] as String?;
    if (startDateStr == null || endDateStr == null) {
      throw FormatException('Period must have start_date and end_date');
    }

    // Handle created_at/updated_at which may be null for some responses
    final createdAtStr = json['created_at'] as String?;
    final updatedAtStr = json['updated_at'] as String?;

    return PeriodResponse(
      id: id,
      title: json['title'] as String? ?? '',
      description: json['description'] as String? ?? '',
      startDate: DateTime.parse(startDateStr),
      endDate: DateTime.parse(endDateStr),
      color: json['color'] as String? ?? '#FFD6A5',
      category:
          PeriodCategoryJson.fromJson(json['category'] as String? ?? 'custom'),
      visibility: PeriodVisibility.fromJson(
          json['visibility'] as String? ?? 'private'),
      sharedWithGroups: (json['shared_with_groups'] as List<dynamic>?)
              ?.map((e) => e as String)
              .toList() ??
          [],
      recurrence: json['recurrence'] != null
          ? RecurrenceRule.fromJson(json['recurrence'] as Map<String, dynamic>)
          : null,
      createdAt: createdAtStr != null
          ? DateTime.parse(createdAtStr)
          : DateTime.now(),
      updatedAt: updatedAtStr != null
          ? DateTime.parse(updatedAtStr)
          : DateTime.now(),
      ownerId: json['owner_id'] as String?,
    );
  }

  /// Converts this [PeriodResponse] to a JSON map.
  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'title': title,
      'description': description,
      'start_date': _formatDate(startDate),
      'end_date': _formatDate(endDate),
      'color': color,
      'category': category.toJson(),
      'visibility': visibility.toJson(),
      'shared_with_groups': sharedWithGroups,
      'recurrence': recurrence?.toJson(),
      'created_at': createdAt.toUtc().toIso8601String(),
      'updated_at': updatedAt.toUtc().toIso8601String(),
      if (ownerId != null) 'owner_id': ownerId,
    };
  }

  /// Format DateTime to YYYY-MM-DD string for API.
  static String _formatDate(DateTime date) {
    return '${date.year}-${date.month.toString().padLeft(2, '0')}-${date.day.toString().padLeft(2, '0')}';
  }

  @override
  String toString() {
    return 'PeriodResponse(id: $id, title: $title, '
        'startDate: $startDate, endDate: $endDate)';
  }

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;
    return other is PeriodResponse && other.id == id;
  }

  @override
  int get hashCode => id.hashCode;
}

/// Request DTO for creating a new period.
class PeriodCreate {
  /// Creates a new [PeriodCreate].
  const PeriodCreate({
    required this.title,
    required this.startDate,
    required this.endDate,
    this.description = '',
    this.color = '#FFD6A5',
    this.category = PeriodCategory.custom,
    this.visibility = PeriodVisibility.private,
    this.sharedWithGroups = const [],
    this.recurrence,
  });

  /// Period title. Required, 1-200 characters.
  final String title;

  /// Period description.
  final String description;

  /// Period start date.
  final DateTime startDate;

  /// Period end date. Must be >= start_date.
  final DateTime endDate;

  /// Period color in hex format (#RRGGBB).
  final String color;

  /// Period category.
  final PeriodCategory category;

  /// Visibility setting (private or shared).
  final PeriodVisibility visibility;

  /// List of group public_ids to share with (required when visibility=shared).
  final List<String> sharedWithGroups;

  /// Recurrence configuration. Null for one-time periods.
  final RecurrenceRule? recurrence;

  /// Converts this [PeriodCreate] to a JSON map for the API.
  Map<String, dynamic> toJson() {
    return {
      'title': title,
      'description': description,
      'start_date': PeriodResponse._formatDate(startDate),
      'end_date': PeriodResponse._formatDate(endDate),
      'color': color,
      'category': category.toJson(),
      'visibility': visibility.toJson(),
      'shared_with_groups': sharedWithGroups,
      if (recurrence != null) 'recurrence': recurrence!.toJson(),
    };
  }

  /// Creates a copy of this [PeriodCreate] with the given fields replaced.
  PeriodCreate copyWith({
    String? title,
    String? description,
    DateTime? startDate,
    DateTime? endDate,
    String? color,
    PeriodCategory? category,
    PeriodVisibility? visibility,
    List<String>? sharedWithGroups,
    RecurrenceRule? recurrence,
  }) {
    return PeriodCreate(
      title: title ?? this.title,
      description: description ?? this.description,
      startDate: startDate ?? this.startDate,
      endDate: endDate ?? this.endDate,
      color: color ?? this.color,
      category: category ?? this.category,
      visibility: visibility ?? this.visibility,
      sharedWithGroups: sharedWithGroups ?? this.sharedWithGroups,
      recurrence: recurrence ?? this.recurrence,
    );
  }
}

/// Request DTO for updating an existing period.
///
/// All fields are optional - only provided fields will be updated.
class PeriodUpdate {
  /// Creates a new [PeriodUpdate].
  const PeriodUpdate({
    this.title,
    this.description,
    this.startDate,
    this.endDate,
    this.color,
    this.category,
    this.visibility,
    this.sharedWithGroups,
    this.recurrence,
  });

  /// Period title.
  final String? title;

  /// Period description.
  final String? description;

  /// Period start date.
  final DateTime? startDate;

  /// Period end date.
  final DateTime? endDate;

  /// Period color in hex format.
  final String? color;

  /// Period category.
  final PeriodCategory? category;

  /// Visibility setting.
  final PeriodVisibility? visibility;

  /// List of group public_ids to share with.
  final List<String>? sharedWithGroups;

  /// Recurrence configuration.
  final RecurrenceRule? recurrence;

  /// Converts this [PeriodUpdate] to a JSON map for the API.
  ///
  /// Only includes non-null fields.
  Map<String, dynamic> toJson() {
    return {
      if (title != null) 'title': title,
      if (description != null) 'description': description,
      if (startDate != null) 'start_date': PeriodResponse._formatDate(startDate!),
      if (endDate != null) 'end_date': PeriodResponse._formatDate(endDate!),
      if (color != null) 'color': color,
      if (category != null) 'category': category!.toJson(),
      if (visibility != null) 'visibility': visibility!.toJson(),
      if (sharedWithGroups != null) 'shared_with_groups': sharedWithGroups,
      if (recurrence != null) 'recurrence': recurrence!.toJson(),
    };
  }

  /// Creates a copy of this [PeriodUpdate] with the given fields replaced.
  PeriodUpdate copyWith({
    String? title,
    String? description,
    DateTime? startDate,
    DateTime? endDate,
    String? color,
    PeriodCategory? category,
    PeriodVisibility? visibility,
    List<String>? sharedWithGroups,
    RecurrenceRule? recurrence,
  }) {
    return PeriodUpdate(
      title: title ?? this.title,
      description: description ?? this.description,
      startDate: startDate ?? this.startDate,
      endDate: endDate ?? this.endDate,
      color: color ?? this.color,
      category: category ?? this.category,
      visibility: visibility ?? this.visibility,
      sharedWithGroups: sharedWithGroups ?? this.sharedWithGroups,
      recurrence: recurrence ?? this.recurrence,
    );
  }
}

/// Extension to convert [PeriodResponse] to [PeriodItem] for UI display.
extension PeriodResponseToPeriodItem on PeriodResponse {
  /// Converts this [PeriodResponse] to a [PeriodItem] for calendar display.
  PeriodItem toPeriodItem() {
    // Parse hex color to Color
    final colorValue =
        int.parse(color.substring(1), radix: 16) + 0xFF000000;

    return PeriodItem(
      id: id,
      title: title,
      startDate: startDate,
      endDate: endDate,
      color: Color(colorValue),
      category: category,
      description: description.isEmpty ? null : description,
    );
  }
}
