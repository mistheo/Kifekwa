// Recurrence rule models for calendar events.
//
// Defines how events repeat over time with support for daily, weekly,
// monthly, and yearly patterns.

/// Frequency of event recurrence.
enum RecurrenceFrequency {
  /// Event repeats every N days.
  daily,

  /// Event repeats every N weeks.
  weekly,

  /// Event repeats every N months.
  monthly,

  /// Event repeats every N years.
  yearly;

  /// Creates a [RecurrenceFrequency] from a JSON string value.
  static RecurrenceFrequency fromJson(String value) {
    return RecurrenceFrequency.values.firstWhere(
      (e) => e.name == value,
      orElse: () => RecurrenceFrequency.weekly,
    );
  }

  /// Converts to JSON string value.
  String toJson() => name;
}

/// Mode for monthly recurrence calculation.
enum MonthlyMode {
  /// Repeat on the same day of month (e.g., every 15th).
  dayOfMonth,

  /// Repeat on the Nth weekday of month (e.g., 2nd Tuesday).
  weekdayOfMonth;

  /// Creates a [MonthlyMode] from a JSON string value.
  static MonthlyMode fromJson(String value) {
    switch (value) {
      case 'day_of_month':
        return MonthlyMode.dayOfMonth;
      case 'weekday_of_month':
        return MonthlyMode.weekdayOfMonth;
      default:
        return MonthlyMode.dayOfMonth;
    }
  }

  /// Converts to JSON string value (snake_case for API).
  String toJson() {
    switch (this) {
      case MonthlyMode.dayOfMonth:
        return 'day_of_month';
      case MonthlyMode.weekdayOfMonth:
        return 'weekday_of_month';
    }
  }
}

/// Recurrence rule for repeating events.
///
/// Defines how an event repeats over time. Supports daily, weekly,
/// monthly, and yearly patterns with configurable intervals.
class RecurrenceRule {
  /// Creates a new [RecurrenceRule].
  const RecurrenceRule({
    required this.frequency,
    this.interval = 1,
    this.daysOfWeek = const [],
    this.monthlyMode = MonthlyMode.dayOfMonth,
    this.weekdayOrdinal,
    this.endDate,
    this.maxOccurrences,
    this.excludedDates = const [],
  });

  /// How often the event repeats (daily, weekly, monthly, yearly).
  final RecurrenceFrequency frequency;

  /// Number of frequency units between occurrences. Default 1.
  final int interval;

  /// Days of week for weekly recurrence (0=Monday...6=Sunday).
  final List<int> daysOfWeek;

  /// How to calculate monthly recurrence. Default DAY_OF_MONTH.
  final MonthlyMode monthlyMode;

  /// Nth occurrence of weekday in month (1-5) for WEEKDAY_OF_MONTH mode.
  final int? weekdayOrdinal;

  /// Date after which recurrence stops. Null means indefinite.
  final DateTime? endDate;

  /// Maximum number of occurrences. Null means unlimited.
  final int? maxOccurrences;

  /// Specific dates to skip in the recurrence pattern.
  final List<DateTime> excludedDates;

  /// Labels for days of the week (French).
  static const List<String> _dayLabels = ['L', 'M', 'M', 'J', 'V', 'S', 'D'];

  /// Returns a human-readable summary of this recurrence rule.
  String get summary {
    final buffer = StringBuffer('\u21bb ');

    // Frequency + interval
    final plural = interval > 1 ? 's' : '';
    switch (frequency) {
      case RecurrenceFrequency.daily:
        buffer.write('Tous les $interval jour$plural');
      case RecurrenceFrequency.weekly:
        buffer.write('Toutes les $interval semaine$plural');
      case RecurrenceFrequency.monthly:
        buffer.write('Tous les $interval mois');
      case RecurrenceFrequency.yearly:
        buffer.write('Tous les $interval an${interval > 1 ? 's' : ''}');
    }

    // Days of week (if weekly and days selected)
    if (frequency == RecurrenceFrequency.weekly && daysOfWeek.isNotEmpty) {
      final sortedDays = List<int>.from(daysOfWeek)..sort();
      final dayNames = sortedDays.map((d) => _dayLabels[d]).join(', ');
      buffer.write(', le $dayNames');
    }

    // End of recurrence
    if (endDate != null) {
      final dateStr =
          '${endDate!.day.toString().padLeft(2, '0')}/${endDate!.month.toString().padLeft(2, '0')}/${endDate!.year}';
      buffer.write(', jusqu\'au $dateStr');
    } else if (maxOccurrences != null) {
      buffer.write(', $maxOccurrences fois');
    }

    return buffer.toString();
  }

  /// Creates a [RecurrenceRule] from a JSON map.
  factory RecurrenceRule.fromJson(Map<String, dynamic> json) {
    return RecurrenceRule(
      frequency: RecurrenceFrequency.fromJson(json['frequency'] as String),
      interval: json['interval'] as int? ?? 1,
      daysOfWeek: (json['days_of_week'] as List<dynamic>?)
              ?.map((e) => e as int)
              .toList() ??
          [],
      monthlyMode: json['monthly_mode'] != null
          ? MonthlyMode.fromJson(json['monthly_mode'] as String)
          : MonthlyMode.dayOfMonth,
      weekdayOrdinal: json['weekday_ordinal'] as int?,
      endDate: json['end_date'] != null
          ? DateTime.parse(json['end_date'] as String)
          : null,
      maxOccurrences: json['max_occurrences'] as int?,
      excludedDates: (json['excluded_dates'] as List<dynamic>?)
              ?.map((e) => DateTime.parse(e as String))
              .toList() ??
          [],
    );
  }

  /// Converts this [RecurrenceRule] to a JSON map.
  Map<String, dynamic> toJson() {
    return {
      'frequency': frequency.toJson(),
      'interval': interval,
      'days_of_week': daysOfWeek,
      'monthly_mode': monthlyMode.toJson(),
      if (weekdayOrdinal != null) 'weekday_ordinal': weekdayOrdinal,
      if (endDate != null) 'end_date': endDate!.toIso8601String().split('T')[0],
      if (maxOccurrences != null) 'max_occurrences': maxOccurrences,
      if (excludedDates.isNotEmpty)
        'excluded_dates':
            excludedDates.map((d) => d.toIso8601String().split('T')[0]).toList(),
    };
  }

  /// Creates a copy of this [RecurrenceRule] with the given fields replaced.
  RecurrenceRule copyWith({
    RecurrenceFrequency? frequency,
    int? interval,
    List<int>? daysOfWeek,
    MonthlyMode? monthlyMode,
    int? weekdayOrdinal,
    DateTime? endDate,
    int? maxOccurrences,
    List<DateTime>? excludedDates,
  }) {
    return RecurrenceRule(
      frequency: frequency ?? this.frequency,
      interval: interval ?? this.interval,
      daysOfWeek: daysOfWeek ?? this.daysOfWeek,
      monthlyMode: monthlyMode ?? this.monthlyMode,
      weekdayOrdinal: weekdayOrdinal ?? this.weekdayOrdinal,
      endDate: endDate ?? this.endDate,
      maxOccurrences: maxOccurrences ?? this.maxOccurrences,
      excludedDates: excludedDates ?? this.excludedDates,
    );
  }

  @override
  String toString() {
    return 'RecurrenceRule(frequency: $frequency, interval: $interval, '
        'daysOfWeek: $daysOfWeek, monthlyMode: $monthlyMode)';
  }

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;
    return other is RecurrenceRule &&
        other.frequency == frequency &&
        other.interval == interval &&
        _listEquals(other.daysOfWeek, daysOfWeek) &&
        other.monthlyMode == monthlyMode &&
        other.weekdayOrdinal == weekdayOrdinal &&
        other.endDate == endDate &&
        other.maxOccurrences == maxOccurrences &&
        _listEquals(other.excludedDates, excludedDates);
  }

  @override
  int get hashCode {
    return Object.hash(
      frequency,
      interval,
      Object.hashAll(daysOfWeek),
      monthlyMode,
      weekdayOrdinal,
      endDate,
      maxOccurrences,
      Object.hashAll(excludedDates),
    );
  }

  static bool _listEquals<T>(List<T> a, List<T> b) {
    if (a.length != b.length) return false;
    for (var i = 0; i < a.length; i++) {
      if (a[i] != b[i]) return false;
    }
    return true;
  }
}
