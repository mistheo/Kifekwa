import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kifekwaapp/core/widgets/neo_button.dart';

import 'helpers/golden_test_helpers.dart';
import 'helpers/test_colors.dart';

void main() {
  group('NeoButton Golden Tests', () {
    final sizes = [
      ('standard', NeoButtonSize.standard),
      ('small', NeoButtonSize.small),
    ];

    for (final (sizeName, size) in sizes) {
      group('Size: $sizeName', () {
        for (final entry in TestColors.entries) {
          final colorName = entry.key;
          final color = entry.value;

          group('Color: $colorName', () {
            testWidgets('normal state', (tester) async {
              final widget = GoldenTestHelpers.wrapForGolden(
                GoldenTestHelpers.wrapWithPadding(
                  NeoButton(
                    label: 'Button',
                    color: color,
                    size: size,
                    onPressed: () {},
                  ),
                ),
              );

              await tester.pumpForGolden(
                widget,
                surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeButton,
              );

              await tester.expectGolden(
                GoldenTestHelpers.goldenPath(
                  widget: 'neo_button',
                  color: colorName,
                  variant: sizeName,
                  state: 'normal',
                ),
              );
            });

            testWidgets('pressed state', (tester) async {
              final widget = GoldenTestHelpers.wrapForGolden(
                GoldenTestHelpers.wrapWithPadding(
                  NeoButton(
                    label: 'Button',
                    color: color,
                    size: size,
                    onPressed: () {},
                  ),
                ),
              );

              await tester.pumpForGolden(
                widget,
                surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeButton,
              );

              // Simulate pressed state
              await tester.pressWidget(find.byType(NeoButton));
              await tester.pump();

              await tester.expectGolden(
                GoldenTestHelpers.goldenPath(
                  widget: 'neo_button',
                  color: colorName,
                  variant: sizeName,
                  state: 'pressed',
                ),
              );
            });

            testWidgets('disabled state', (tester) async {
              final widget = GoldenTestHelpers.wrapForGolden(
                GoldenTestHelpers.wrapWithPadding(
                  NeoButton(
                    label: 'Button',
                    color: color,
                    size: size,
                    enabled: false,
                  ),
                ),
              );

              await tester.pumpForGolden(
                widget,
                surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeButton,
              );

              await tester.expectGolden(
                GoldenTestHelpers.goldenPath(
                  widget: 'neo_button',
                  color: colorName,
                  variant: sizeName,
                  state: 'disabled',
                ),
              );
            });
          });
        }
      });
    }

    // fullWidth variant
    group('fullWidth variant', () {
      for (final entry in TestColors.entries) {
        final colorName = entry.key;
        final color = entry.value;

        testWidgets('fullWidth $colorName', (tester) async {
          final widget = GoldenTestHelpers.wrapForGolden(
            GoldenTestHelpers.wrapWithPadding(
              SizedBox(
                width: 200,
                child: NeoButton(
                  label: 'Full Width',
                  color: color,
                  fullWidth: true,
                  onPressed: () {},
                ),
              ),
            ),
          );

          await tester.pumpForGolden(
            widget,
            surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeButton,
          );

          await tester.expectGolden(
            GoldenTestHelpers.goldenPath(
              widget: 'neo_button',
              color: colorName,
              variant: 'fullWidth',
              state: 'normal',
            ),
          );
        });
      }
    });
  });
}
