/// API endpoint constants for the Kifekwa application.
///
/// This class provides a centralized location for all API route definitions,
/// making it easy to maintain and update endpoints across the app.
abstract class ApiEndpoints {
  // ============================================================================
  // Health & Status
  // ============================================================================

  /// Health check endpoint (returns API status and dependencies health)
  static const String health = '/health';

  /// Readiness check endpoint (verifies API is ready to serve requests)
  static const String ready = '/ready';

  // ============================================================================
  // Authentication
  // ============================================================================

  /// Register a new user account
  static const String authRegister = '/auth/register';

  /// Login with email/username and password
  static const String authLogin = '/auth/login';

  /// Logout and invalidate current token
  static const String authLogout = '/auth/logout';

  /// Refresh access token using refresh token
  static const String authRefresh = '/auth/refresh';

  /// Recover account using recovery code
  static const String authRecover = '/auth/recover';

  // ============================================================================
  // Users
  // ============================================================================

  /// Users collection endpoint
  static const String users = '/users';

  /// Current authenticated user profile
  static const String usersMe = '/users/me';

  /// Get user by ID
  static String user(String id) => '/users/$id';

  // ============================================================================
  // Groups
  // ============================================================================

  /// Groups collection endpoint
  static const String groups = '/groups';

  /// Get/Update/Delete a specific group
  static String group(String id) => '/groups/$id';

  /// List members of a group
  static String groupMembers(String groupId) => '/groups/$groupId/members';

  /// Get/Update/Delete a specific member
  static String groupMember(String groupId, String memberId) =>
      '/groups/$groupId/members/$memberId';

  /// Accept a group invitation
  static String groupMemberAccept(String groupId, String memberId) =>
      '/groups/$groupId/members/$memberId/accept';

  /// Reject a group invitation
  static String groupMemberReject(String groupId, String memberId) =>
      '/groups/$groupId/members/$memberId/reject';

  /// Request to join a public group
  static String groupJoin(String groupId) => '/groups/$groupId/join';

  /// Transfer group ownership
  static String groupTransfer(String groupId) => '/groups/$groupId/transfer';

  // ============================================================================
  // Files
  // ============================================================================

  /// Files collection endpoint
  static const String files = '/files';

  /// Get/Delete a specific file
  static String file(String id) => '/files/$id';

  // ============================================================================
  // Avatars
  // ============================================================================

  /// Avatars collection endpoint
  static const String avatars = '/avatars';

  /// Get a specific avatar
  static String avatar(String id) => '/avatars/$id';

  // ============================================================================
  // Events
  // ============================================================================

  /// Events collection endpoint
  static const String events = '/events';

  /// Get/Update/Delete a specific event
  static String event(String id) => '/events/$id';

  /// Get events within a date range
  static const String eventsRange = '/events/range';

  /// Invite users/groups to an event
  static String eventInvite(String id) => '/events/$id/invite';

  /// Respond to an event invitation (accept/decline/maybe)
  static String eventRespond(String id) => '/events/$id/respond';

  // ============================================================================
  // Periods
  // ============================================================================

  /// Periods collection endpoint
  static const String periods = '/periods';

  /// Get/Update/Delete a specific period
  static String period(String id) => '/periods/$id';

  /// Get periods within a date range
  static const String periodsRange = '/periods/range';
}
