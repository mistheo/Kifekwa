import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:kifekwaapp/main.dart';

void main() {
  testWidgets('App displays Kifekwa? logo', (WidgetTester tester) async {
    // Build our app and trigger a frame.
    await tester.pumpWidget(const ProviderScope(child: KifekwaApp()));

    // Verify that the logo text is displayed.
    expect(find.text('K?'), findsOneWidget);
    expect(find.text('Kifekwa?'), findsOneWidget);
    expect(find.text('Setup complet'), findsOneWidget);
  });
}
