import '../features/shared/modals/create_chooser_sheet.dart';

/// Route path constants for the Kifekwa application.
///
/// These constants provide a centralized location for all route paths,
/// ensuring consistency and enabling easy refactoring.
abstract class RoutePaths {
  // ==========================================================================
  // Root & Splash
  // ==========================================================================
  static const String splash = '/';

  // ==========================================================================
  // Authentication Routes
  // ==========================================================================
  static const String login = '/login';
  static const String register = '/register';
  static const String recovery = '/recovery';

  // ==========================================================================
  // Main Tab Routes (Shell)
  // ==========================================================================
  static const String calendar = '/calendar';
  static const String groups = '/groups';
  static const String notifications = '/notifications';
  static const String profile = '/profile';

  // ==========================================================================
  // Calendar Sub-routes
  // ==========================================================================
  static const String calendarNewEvent = '/calendar/new';
  static const String calendarEventDetail = '/calendar/event/:id';
  static const String calendarEventEdit = '/calendar/event/:id/edit';
  static const String calendarPeriodDetail = '/calendar/period/:id';
  static const String calendarPeriodEdit = '/calendar/period/:id/edit';

  // ==========================================================================
  // Groups Sub-routes
  // ==========================================================================
  static const String groupsNew = '/groups/new';
  static const String groupDetail = '/groups/:id';
  static const String groupEdit = '/groups/:id/edit';
  static const String groupInvite = '/groups/:id/invite';

  // ==========================================================================
  // Profile Sub-routes
  // ==========================================================================
  static const String profileEdit = '/profile/edit';
  static const String profileNotifications = '/profile/notifications';
  static const String profileSettings = '/profile/settings';

  // ==========================================================================
  // Helper Methods for Parameterized Routes
  // ==========================================================================

  /// Returns the path for an event detail screen.
  static String eventDetail(String id) => '/calendar/event/$id';

  /// Returns the path for an event edit screen.
  static String eventEdit(String id) => '/calendar/event/$id/edit';

  /// Returns the path for a period detail screen.
  static String periodDetail(String id) => '/calendar/period/$id';

  /// Returns the path for a period edit screen.
  static String periodEdit(String id) => '/calendar/period/$id/edit';

  /// Returns the path for a group detail screen.
  static String group(String id) => '/groups/$id';

  /// Returns the path for a group edit screen.
  static String groupEditById(String id) => '/groups/$id/edit';

  /// Returns the path for a group invite screen.
  static String groupInviteById(String id) => '/groups/$id/invite';

  /// Returns the path for the new event/period creation screen.
  ///
  /// If [type] is provided, adds a query parameter to pre-select the type.
  static String calendarNew({CreateType? type}) {
    if (type == null) return calendarNewEvent;
    return '$calendarNewEvent?type=${type.name}';
  }
}
