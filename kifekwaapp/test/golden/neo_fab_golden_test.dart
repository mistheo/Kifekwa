import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kifekwaapp/core/theme/app_colors.dart';
import 'package:kifekwaapp/core/widgets/neo_fab.dart';

import 'helpers/golden_test_helpers.dart';
import 'helpers/test_colors.dart';

void main() {
  group('NeoFAB Golden Tests', () {
    for (final entry in TestColors.entries) {
      final colorName = entry.key;
      final color = entry.value;

      group('Color: $colorName', () {
        testWidgets('normal state', (tester) async {
          final widget = GoldenTestHelpers.wrapForGolden(
            GoldenTestHelpers.wrapWithPadding(
              NeoFAB(
                color: color,
                onPressed: () {},
              ),
            ),
          );

          await tester.pumpForGolden(
            widget,
            surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeFab,
          );

          await tester.expectGolden(
            GoldenTestHelpers.goldenPath(
              widget: 'neo_fab',
              color: colorName,
              variant: 'default',
              state: 'normal',
            ),
          );
        });

        testWidgets('pressed state', (tester) async {
          final widget = GoldenTestHelpers.wrapForGolden(
            GoldenTestHelpers.wrapWithPadding(
              NeoFAB(
                color: color,
                onPressed: () {},
              ),
            ),
          );

          await tester.pumpForGolden(
            widget,
            surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeFab,
          );

          await tester.pressWidget(find.byType(NeoFAB));
          await tester.pump();

          await tester.expectGolden(
            GoldenTestHelpers.goldenPath(
              widget: 'neo_fab',
              color: colorName,
              variant: 'default',
              state: 'pressed',
            ),
          );
        });

        testWidgets('disabled state', (tester) async {
          final widget = GoldenTestHelpers.wrapForGolden(
            GoldenTestHelpers.wrapWithPadding(
              NeoFAB(
                color: color,
                enabled: false,
              ),
            ),
          );

          await tester.pumpForGolden(
            widget,
            surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeFab,
          );

          await tester.expectGolden(
            GoldenTestHelpers.goldenPath(
              widget: 'neo_fab',
              color: colorName,
              variant: 'default',
              state: 'disabled',
            ),
          );
        });
      });
    }

    // Custom icon test
    testWidgets('with custom icon', (tester) async {
      final widget = GoldenTestHelpers.wrapForGolden(
        GoldenTestHelpers.wrapWithPadding(
          NeoFAB(
            color: AppColors.hotPink,
            onPressed: () {},
            child: const Icon(Icons.edit, color: AppColors.border),
          ),
        ),
      );

      await tester.pumpForGolden(
        widget,
        surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeFab,
      );

      await tester.expectGolden(
        GoldenTestHelpers.goldenPathSimple(
          widget: 'neo_fab',
          variant: 'custom_icon',
          state: 'normal',
        ),
      );
    });
  });
}
