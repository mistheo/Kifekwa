import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kifekwaapp/core/widgets/neo_toggle.dart';

import 'helpers/golden_test_helpers.dart';
import 'helpers/test_colors.dart';

void main() {
  group('NeoToggle Golden Tests', () {
    // 2 options tests
    group('2 options', () {
      for (final entry in TestColors.entries) {
        final colorName = entry.key;
        final color = entry.value;

        testWidgets('first selected $colorName', (tester) async {
          final widget = GoldenTestHelpers.wrapForGolden(
            GoldenTestHelpers.wrapWithPadding(
              SizedBox(
                width: 300,
                child: NeoToggle<String>(
                  options: const [
                    NeoToggleOption(value: 'option1', label: 'Option 1'),
                    NeoToggleOption(value: 'option2', label: 'Option 2'),
                  ],
                  selectedValue: 'option1',
                  color: color,
                  onChanged: (_) {},
                ),
              ),
            ),
          );

          await tester.pumpForGolden(
            widget,
            surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeToggle,
          );

          await tester.expectGolden(
            GoldenTestHelpers.goldenPath(
              widget: 'neo_toggle',
              color: colorName,
              variant: '2options_first',
              state: 'selected',
            ),
          );
        });

        testWidgets('second selected $colorName', (tester) async {
          final widget = GoldenTestHelpers.wrapForGolden(
            GoldenTestHelpers.wrapWithPadding(
              SizedBox(
                width: 300,
                child: NeoToggle<String>(
                  options: const [
                    NeoToggleOption(value: 'option1', label: 'Option 1'),
                    NeoToggleOption(value: 'option2', label: 'Option 2'),
                  ],
                  selectedValue: 'option2',
                  color: color,
                  onChanged: (_) {},
                ),
              ),
            ),
          );

          await tester.pumpForGolden(
            widget,
            surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeToggle,
          );

          await tester.expectGolden(
            GoldenTestHelpers.goldenPath(
              widget: 'neo_toggle',
              color: colorName,
              variant: '2options_second',
              state: 'selected',
            ),
          );
        });
      }
    });

    // 3 options tests
    group('3 options', () {
      for (final entry in TestColors.entries) {
        final colorName = entry.key;
        final color = entry.value;

        testWidgets('first selected $colorName', (tester) async {
          final widget = GoldenTestHelpers.wrapForGolden(
            GoldenTestHelpers.wrapWithPadding(
              SizedBox(
                width: 300,
                child: NeoToggle<String>(
                  options: const [
                    NeoToggleOption(value: 'week', label: 'Semaine'),
                    NeoToggleOption(value: 'month', label: 'Mois'),
                    NeoToggleOption(value: 'list', label: 'Liste'),
                  ],
                  selectedValue: 'week',
                  color: color,
                  onChanged: (_) {},
                ),
              ),
            ),
          );

          await tester.pumpForGolden(
            widget,
            surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeToggle,
          );

          await tester.expectGolden(
            GoldenTestHelpers.goldenPath(
              widget: 'neo_toggle',
              color: colorName,
              variant: '3options_first',
              state: 'selected',
            ),
          );
        });

        testWidgets('middle selected $colorName', (tester) async {
          final widget = GoldenTestHelpers.wrapForGolden(
            GoldenTestHelpers.wrapWithPadding(
              SizedBox(
                width: 300,
                child: NeoToggle<String>(
                  options: const [
                    NeoToggleOption(value: 'week', label: 'Semaine'),
                    NeoToggleOption(value: 'month', label: 'Mois'),
                    NeoToggleOption(value: 'list', label: 'Liste'),
                  ],
                  selectedValue: 'month',
                  color: color,
                  onChanged: (_) {},
                ),
              ),
            ),
          );

          await tester.pumpForGolden(
            widget,
            surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeToggle,
          );

          await tester.expectGolden(
            GoldenTestHelpers.goldenPath(
              widget: 'neo_toggle',
              color: colorName,
              variant: '3options_middle',
              state: 'selected',
            ),
          );
        });

        testWidgets('last selected $colorName', (tester) async {
          final widget = GoldenTestHelpers.wrapForGolden(
            GoldenTestHelpers.wrapWithPadding(
              SizedBox(
                width: 300,
                child: NeoToggle<String>(
                  options: const [
                    NeoToggleOption(value: 'week', label: 'Semaine'),
                    NeoToggleOption(value: 'month', label: 'Mois'),
                    NeoToggleOption(value: 'list', label: 'Liste'),
                  ],
                  selectedValue: 'list',
                  color: color,
                  onChanged: (_) {},
                ),
              ),
            ),
          );

          await tester.pumpForGolden(
            widget,
            surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeToggle,
          );

          await tester.expectGolden(
            GoldenTestHelpers.goldenPath(
              widget: 'neo_toggle',
              color: colorName,
              variant: '3options_last',
              state: 'selected',
            ),
          );
        });
      }
    });

    // Disabled tests
    group('Disabled', () {
      for (final entry in TestColors.entries) {
        final colorName = entry.key;
        final color = entry.value;

        testWidgets('disabled $colorName', (tester) async {
          final widget = GoldenTestHelpers.wrapForGolden(
            GoldenTestHelpers.wrapWithPadding(
              SizedBox(
                width: 300,
                child: NeoToggle<String>(
                  options: const [
                    NeoToggleOption(value: 'option1', label: 'Option 1'),
                    NeoToggleOption(value: 'option2', label: 'Option 2'),
                  ],
                  selectedValue: 'option1',
                  color: color,
                  enabled: false,
                ),
              ),
            ),
          );

          await tester.pumpForGolden(
            widget,
            surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeToggle,
          );

          await tester.expectGolden(
            GoldenTestHelpers.goldenPath(
              widget: 'neo_toggle',
              color: colorName,
              variant: 'disabled',
              state: 'normal',
            ),
          );
        });
      }
    });
  });
}
