import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'route_paths.dart';
import 'shell/main_shell.dart';
import '../core/auth/auth_state_provider.dart';
import '../features/_placeholder/placeholder_screen.dart';
import '../features/auth/presentation/login_screen.dart';
import '../features/calendar/presentation/calendar_screen.dart';
import '../features/calendar/presentation/event_detail_screen.dart';
import '../features/calendar/presentation/event_form_screen.dart';
import '../features/auth/presentation/recovery_screen.dart';
import '../features/auth/presentation/register_screen.dart';
import '../features/auth/presentation/splash_screen.dart';

// Keys for navigator branches (needed for StatefulShellRoute)
final _rootNavigatorKey = GlobalKey<NavigatorState>();
final _shellNavigatorCalendarKey =
    GlobalKey<NavigatorState>(debugLabel: 'calendar');
final _shellNavigatorGroupsKey =
    GlobalKey<NavigatorState>(debugLabel: 'groups');
final _shellNavigatorNotificationsKey =
    GlobalKey<NavigatorState>(debugLabel: 'notifications');
final _shellNavigatorProfileKey =
    GlobalKey<NavigatorState>(debugLabel: 'profile');

/// Provider that triggers router refresh when auth state changes.
final _routerRefreshListenableProvider = Provider<ValueNotifier<int>>((ref) {
  final notifier = ValueNotifier<int>(0);

  // Listen to auth state changes and trigger router refresh
  ref.listen(authStateProvider, (previous, next) {
    notifier.value++;
  });

  return notifier;
});

/// Router provider that watches auth state and creates appropriate redirects.
final routerProvider = Provider<GoRouter>((ref) {
  // Watch auth state to use in redirect logic
  final authState = ref.watch(authStateProvider);
  final refreshListenable = ref.watch(_routerRefreshListenableProvider);

  return GoRouter(
    navigatorKey: _rootNavigatorKey,
    initialLocation: RoutePaths.splash,
    debugLogDiagnostics: true,

    // Refresh router when auth state changes
    refreshListenable: refreshListenable,

    // Global redirect logic for authentication
    redirect: (context, state) {
      final isOnSplash = state.matchedLocation == RoutePaths.splash;
      final isOnAuthRoute = _isAuthRoute(state.matchedLocation);
      final isAuthenticated = authState.isAuthenticated;
      final isUnknown = authState.isUnknown;

      // While checking auth status, stay on splash
      if (isUnknown) {
        return isOnSplash ? null : RoutePaths.splash;
      }

      // If not authenticated and not on auth route, redirect to login
      if (!isAuthenticated && !isOnAuthRoute && !isOnSplash) {
        return RoutePaths.login;
      }

      // If authenticated and on auth route (login/register/recovery), redirect to calendar
      if (isAuthenticated && isOnAuthRoute) {
        return RoutePaths.calendar;
      }

      // If authenticated and on splash, redirect to calendar
      if (isAuthenticated && isOnSplash) {
        return RoutePaths.calendar;
      }

      // If not authenticated and on splash, redirect to login
      if (!isAuthenticated && isOnSplash) {
        return RoutePaths.login;
      }

      // No redirect needed
      return null;
    },

    routes: [
      // ======================================================================
      // Splash Screen
      // ======================================================================
      GoRoute(
        path: RoutePaths.splash,
        builder: (context, state) => const SplashScreen(),
      ),

      // ======================================================================
      // Authentication Routes (outside shell, no bottom nav)
      // ======================================================================
      GoRoute(
        path: RoutePaths.login,
        builder: (context, state) => const LoginScreen(),
      ),
      GoRoute(
        path: RoutePaths.register,
        builder: (context, state) => const RegisterScreen(),
      ),
      GoRoute(
        path: RoutePaths.recovery,
        builder: (context, state) => const RecoveryScreen(),
      ),

      // ======================================================================
      // Main Shell with Bottom Navigation
      // ======================================================================
      StatefulShellRoute.indexedStack(
        builder: (context, state, navigationShell) {
          return MainShell(navigationShell: navigationShell);
        },
        branches: [
          // ==================================================================
          // Tab 0: Calendar
          // ==================================================================
          StatefulShellBranch(
            navigatorKey: _shellNavigatorCalendarKey,
            routes: [
              GoRoute(
                path: RoutePaths.calendar,
                builder: (context, state) => const CalendarScreen(),
                routes: [
                  // New event/period form
                  GoRoute(
                    path: 'new',
                    builder: (context, state) {
                      final type = state.uri.queryParameters['type'];
                      final isPeriod = type == 'period';
                      return EventFormScreen(isPeriod: isPeriod);
                    },
                  ),
                  // Event detail
                  GoRoute(
                    path: 'event/:id',
                    builder: (context, state) {
                      final eventId = state.pathParameters['id']!;
                      return EventDetailScreen(eventId: eventId);
                    },
                    routes: [
                      // Event edit
                      GoRoute(
                        path: 'edit',
                        builder: (context, state) {
                          final eventId = state.pathParameters['id']!;
                          return EventFormScreen(
                            isPeriod: false,
                            editId: eventId,
                          );
                        },
                      ),
                    ],
                  ),
                  // Period detail
                  GoRoute(
                    path: 'period/:id',
                    builder: (context, state) {
                      final periodId = state.pathParameters['id']!;
                      return PlaceholderScreen(
                        title: 'Periode',
                        subtitle: 'ID: $periodId',
                        icon: Icons.date_range,
                        showBackButton: true,
                      );
                    },
                    routes: [
                      // Period edit
                      GoRoute(
                        path: 'edit',
                        builder: (context, state) {
                          final periodId = state.pathParameters['id']!;
                          return EventFormScreen(
                            isPeriod: true,
                            editId: periodId,
                          );
                        },
                      ),
                    ],
                  ),
                ],
              ),
            ],
          ),

          // ==================================================================
          // Tab 1: Groups
          // ==================================================================
          StatefulShellBranch(
            navigatorKey: _shellNavigatorGroupsKey,
            routes: [
              GoRoute(
                path: RoutePaths.groups,
                builder: (context, state) => const PlaceholderScreen(
                  title: 'Groupes',
                  subtitle: 'Vos groupes et contacts',
                  icon: Icons.group,
                  backgroundColor: Color(0xFFFFF8E7),
                ),
                routes: [
                  // New group form
                  GoRoute(
                    path: 'new',
                    builder: (context, state) => const PlaceholderScreen(
                      title: 'Nouveau groupe',
                      icon: Icons.group_add,
                      showBackButton: true,
                    ),
                  ),
                  // Group detail
                  GoRoute(
                    path: ':id',
                    builder: (context, state) {
                      final groupId = state.pathParameters['id']!;
                      return PlaceholderScreen(
                        title: 'Groupe',
                        subtitle: 'ID: $groupId',
                        icon: Icons.group,
                        showBackButton: true,
                      );
                    },
                    routes: [
                      // Group edit
                      GoRoute(
                        path: 'edit',
                        builder: (context, state) {
                          final groupId = state.pathParameters['id']!;
                          return PlaceholderScreen(
                            title: 'Modifier le groupe',
                            subtitle: 'ID: $groupId',
                            icon: Icons.edit,
                            showBackButton: true,
                          );
                        },
                      ),
                      // Invite members
                      GoRoute(
                        path: 'invite',
                        builder: (context, state) {
                          final groupId = state.pathParameters['id']!;
                          return PlaceholderScreen(
                            title: 'Inviter des membres',
                            subtitle: 'Groupe ID: $groupId',
                            icon: Icons.person_add,
                            showBackButton: true,
                          );
                        },
                      ),
                    ],
                  ),
                ],
              ),
            ],
          ),

          // ==================================================================
          // Tab 2: Notifications
          // ==================================================================
          StatefulShellBranch(
            navigatorKey: _shellNavigatorNotificationsKey,
            routes: [
              GoRoute(
                path: RoutePaths.notifications,
                builder: (context, state) => const PlaceholderScreen(
                  title: 'Notifications',
                  subtitle: 'Vos rappels et alertes',
                  icon: Icons.notifications,
                  backgroundColor: Color(0xFFFFF8E7),
                ),
              ),
            ],
          ),

          // ==================================================================
          // Tab 3: Profile
          // ==================================================================
          StatefulShellBranch(
            navigatorKey: _shellNavigatorProfileKey,
            routes: [
              GoRoute(
                path: RoutePaths.profile,
                builder: (context, state) => const PlaceholderScreen(
                  title: 'Profil',
                  subtitle: 'Vos informations et reglages',
                  icon: Icons.person,
                  backgroundColor: Color(0xFFFFF8E7),
                ),
                routes: [
                  GoRoute(
                    path: 'edit',
                    builder: (context, state) => const PlaceholderScreen(
                      title: 'Modifier le profil',
                      icon: Icons.edit,
                      showBackButton: true,
                    ),
                  ),
                  GoRoute(
                    path: 'notifications',
                    builder: (context, state) => const PlaceholderScreen(
                      title: 'Pref. notifications',
                      subtitle: 'Configurez vos rappels',
                      icon: Icons.notifications_active,
                      showBackButton: true,
                    ),
                  ),
                  GoRoute(
                    path: 'settings',
                    builder: (context, state) => const PlaceholderScreen(
                      title: 'Reglages',
                      icon: Icons.settings,
                      showBackButton: true,
                    ),
                  ),
                ],
              ),
            ],
          ),
        ],
      ),
    ],

    // Error page for unmatched routes
    errorBuilder: (context, state) => PlaceholderScreen(
      title: 'Page non trouvee',
      subtitle: 'Route: ${state.uri}',
      icon: Icons.error_outline,
      backgroundColor: const Color(0xFFFFADAD), // error/coral
      showBackButton: true,
    ),
  );
});

/// Helper to determine if a route is an auth route.
bool _isAuthRoute(String location) {
  return location == RoutePaths.login ||
      location == RoutePaths.register ||
      location == RoutePaths.recovery;
}
