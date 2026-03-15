// Notification rule model for calendar events.
//
// Defines when notifications should be sent before an event starts.

/// Notification rule for an event.
///
/// Defines when notifications should be sent before an event starts.
/// Notifications are sent to all invited participants (groups + users).
class NotifRule {
  /// Creates a new [NotifRule].
  const NotifRule({
    required this.offsetMinutes,
  });

  /// Minutes before event start to send notification. Must be >= 0.
  final int offsetMinutes;

  /// Creates a [NotifRule] from a JSON map.
  factory NotifRule.fromJson(Map<String, dynamic> json) {
    final offsetMinutes = json['offset_minutes'] as int? ?? 0;
    return NotifRule(offsetMinutes: offsetMinutes);
  }

  /// Converts this [NotifRule] to a JSON map.
  Map<String, dynamic> toJson() {
    return {
      'offset_minutes': offsetMinutes,
    };
  }

  /// Creates a copy of this [NotifRule] with the given fields replaced.
  NotifRule copyWith({
    int? offsetMinutes,
  }) {
    return NotifRule(
      offsetMinutes: offsetMinutes ?? this.offsetMinutes,
    );
  }

  /// Returns a human-readable label for the offset.
  ///
  /// Examples: "5 min", "15 min", "1h", "2h", "1 jour"
  String get offsetLabel {
    if (offsetMinutes < 60) {
      return '$offsetMinutes min';
    } else if (offsetMinutes < 1440) {
      final hours = offsetMinutes ~/ 60;
      return '${hours}h';
    } else {
      final days = offsetMinutes ~/ 1440;
      return days == 1 ? '1 jour' : '$days jours';
    }
  }

  @override
  String toString() {
    return 'NotifRule(offsetMinutes: $offsetMinutes)';
  }

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;
    return other is NotifRule && other.offsetMinutes == offsetMinutes;
  }

  @override
  int get hashCode => offsetMinutes.hashCode;
}
