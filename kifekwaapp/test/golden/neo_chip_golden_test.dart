import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kifekwaapp/core/widgets/neo_chip.dart';

import 'helpers/golden_test_helpers.dart';
import 'helpers/test_colors.dart';

void main() {
  group('NeoChip Golden Tests', () {
    // Standard size tests
    group('Standard size', () {
      group('Unselected', () {
        for (final entry in TestColors.entries) {
          final colorName = entry.key;
          final color = entry.value;

          testWidgets('normal $colorName', (tester) async {
            final widget = GoldenTestHelpers.wrapForGolden(
              GoldenTestHelpers.wrapWithPadding(
                NeoChip(
                  label: 'Chip Label',
                  isSelected: false,
                  color: color,
                  onSelected: (_) {},
                ),
              ),
            );

            await tester.pumpForGolden(
              widget,
              surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeChip,
            );

            await tester.expectGolden(
              GoldenTestHelpers.goldenPath(
                widget: 'neo_chip',
                color: colorName,
                variant: 'standard_unselected',
                state: 'normal',
              ),
            );
          });

          testWidgets('disabled $colorName', (tester) async {
            final widget = GoldenTestHelpers.wrapForGolden(
              GoldenTestHelpers.wrapWithPadding(
                NeoChip(
                  label: 'Chip Label',
                  isSelected: false,
                  color: color,
                  enabled: false,
                ),
              ),
            );

            await tester.pumpForGolden(
              widget,
              surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeChip,
            );

            await tester.expectGolden(
              GoldenTestHelpers.goldenPath(
                widget: 'neo_chip',
                color: colorName,
                variant: 'standard_unselected',
                state: 'disabled',
              ),
            );
          });
        }
      });

      group('Selected', () {
        for (final entry in TestColors.entries) {
          final colorName = entry.key;
          final color = entry.value;

          testWidgets('normal $colorName', (tester) async {
            final widget = GoldenTestHelpers.wrapForGolden(
              GoldenTestHelpers.wrapWithPadding(
                NeoChip(
                  label: 'Chip Label',
                  isSelected: true,
                  color: color,
                  onSelected: (_) {},
                ),
              ),
            );

            await tester.pumpForGolden(
              widget,
              surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeChip,
            );

            await tester.expectGolden(
              GoldenTestHelpers.goldenPath(
                widget: 'neo_chip',
                color: colorName,
                variant: 'standard_selected',
                state: 'normal',
              ),
            );
          });

          testWidgets('pressed $colorName', (tester) async {
            final widget = GoldenTestHelpers.wrapForGolden(
              GoldenTestHelpers.wrapWithPadding(
                NeoChip(
                  label: 'Chip Label',
                  isSelected: true,
                  color: color,
                  onSelected: (_) {},
                ),
              ),
            );

            await tester.pumpForGolden(
              widget,
              surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeChip,
            );

            await tester.pressWidget(find.byType(NeoChip));
            await tester.pump();

            await tester.expectGolden(
              GoldenTestHelpers.goldenPath(
                widget: 'neo_chip',
                color: colorName,
                variant: 'standard_selected',
                state: 'pressed',
              ),
            );
          });

          testWidgets('disabled $colorName', (tester) async {
            final widget = GoldenTestHelpers.wrapForGolden(
              GoldenTestHelpers.wrapWithPadding(
                NeoChip(
                  label: 'Chip Label',
                  isSelected: true,
                  color: color,
                  enabled: false,
                ),
              ),
            );

            await tester.pumpForGolden(
              widget,
              surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeChip,
            );

            await tester.expectGolden(
              GoldenTestHelpers.goldenPath(
                widget: 'neo_chip',
                color: colorName,
                variant: 'standard_selected',
                state: 'disabled',
              ),
            );
          });
        }
      });
    });

    // Small size tests
    group('Small size', () {
      group('Unselected', () {
        for (final entry in TestColors.entries) {
          final colorName = entry.key;
          final color = entry.value;

          testWidgets('normal $colorName', (tester) async {
            final widget = GoldenTestHelpers.wrapForGolden(
              GoldenTestHelpers.wrapWithPadding(
                NeoChip(
                  label: 'Small',
                  isSelected: false,
                  color: color,
                  small: true,
                  onSelected: (_) {},
                ),
              ),
            );

            await tester.pumpForGolden(
              widget,
              surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeChip,
            );

            await tester.expectGolden(
              GoldenTestHelpers.goldenPath(
                widget: 'neo_chip',
                color: colorName,
                variant: 'small_unselected',
                state: 'normal',
              ),
            );
          });

          testWidgets('disabled $colorName', (tester) async {
            final widget = GoldenTestHelpers.wrapForGolden(
              GoldenTestHelpers.wrapWithPadding(
                NeoChip(
                  label: 'Small',
                  isSelected: false,
                  color: color,
                  small: true,
                  enabled: false,
                ),
              ),
            );

            await tester.pumpForGolden(
              widget,
              surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeChip,
            );

            await tester.expectGolden(
              GoldenTestHelpers.goldenPath(
                widget: 'neo_chip',
                color: colorName,
                variant: 'small_unselected',
                state: 'disabled',
              ),
            );
          });
        }
      });

      group('Selected', () {
        for (final entry in TestColors.entries) {
          final colorName = entry.key;
          final color = entry.value;

          testWidgets('normal $colorName', (tester) async {
            final widget = GoldenTestHelpers.wrapForGolden(
              GoldenTestHelpers.wrapWithPadding(
                NeoChip(
                  label: 'Small',
                  isSelected: true,
                  color: color,
                  small: true,
                  onSelected: (_) {},
                ),
              ),
            );

            await tester.pumpForGolden(
              widget,
              surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeChip,
            );

            await tester.expectGolden(
              GoldenTestHelpers.goldenPath(
                widget: 'neo_chip',
                color: colorName,
                variant: 'small_selected',
                state: 'normal',
              ),
            );
          });

          testWidgets('pressed $colorName', (tester) async {
            final widget = GoldenTestHelpers.wrapForGolden(
              GoldenTestHelpers.wrapWithPadding(
                NeoChip(
                  label: 'Small',
                  isSelected: true,
                  color: color,
                  small: true,
                  onSelected: (_) {},
                ),
              ),
            );

            await tester.pumpForGolden(
              widget,
              surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeChip,
            );

            await tester.pressWidget(find.byType(NeoChip));
            await tester.pump();

            await tester.expectGolden(
              GoldenTestHelpers.goldenPath(
                widget: 'neo_chip',
                color: colorName,
                variant: 'small_selected',
                state: 'pressed',
              ),
            );
          });

          testWidgets('disabled $colorName', (tester) async {
            final widget = GoldenTestHelpers.wrapForGolden(
              GoldenTestHelpers.wrapWithPadding(
                NeoChip(
                  label: 'Small',
                  isSelected: true,
                  color: color,
                  small: true,
                  enabled: false,
                ),
              ),
            );

            await tester.pumpForGolden(
              widget,
              surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeChip,
            );

            await tester.expectGolden(
              GoldenTestHelpers.goldenPath(
                widget: 'neo_chip',
                color: colorName,
                variant: 'small_selected',
                state: 'disabled',
              ),
            );
          });
        }
      });
    });

    // With icon tests
    group('With icon', () {
      for (final entry in TestColors.entries) {
        final colorName = entry.key;
        final color = entry.value;

        testWidgets('with icon $colorName', (tester) async {
          final widget = GoldenTestHelpers.wrapForGolden(
            GoldenTestHelpers.wrapWithPadding(
              NeoChip(
                label: 'Alice',
                isSelected: true,
                color: color,
                icon: Icons.close,
                onSelected: (_) {},
              ),
            ),
          );

          await tester.pumpForGolden(
            widget,
            surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeChip,
          );

          await tester.expectGolden(
            GoldenTestHelpers.goldenPath(
              widget: 'neo_chip',
              color: colorName,
              variant: 'with_icon',
              state: 'normal',
            ),
          );
        });
      }
    });
  });
}
