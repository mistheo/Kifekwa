import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kifekwaapp/core/widgets/neo_card.dart';

import 'helpers/golden_test_helpers.dart';
import 'helpers/test_colors.dart';

void main() {
  group('NeoCard Golden Tests', () {
    final styles = [
      ('standard', NeoCardStyle.standard),
      ('flat', NeoCardStyle.flat),
      ('small', NeoCardStyle.small),
      ('elevated', NeoCardStyle.elevated),
    ];

    for (final (styleName, style) in styles) {
      group('Style: $styleName', () {
        for (final entry in TestColors.entries) {
          final colorName = entry.key;
          final color = entry.value;

          group('Color: $colorName', () {
            testWidgets('normal state', (tester) async {
              final widget = GoldenTestHelpers.wrapForGolden(
                GoldenTestHelpers.wrapWithPadding(
                  NeoCard(
                    color: color,
                    style: style,
                    child: const SizedBox(width: 150, height: 80),
                  ),
                ),
              );

              await tester.pumpForGolden(
                widget,
                surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeCard,
              );

              await tester.expectGolden(
                GoldenTestHelpers.goldenPath(
                  widget: 'neo_card',
                  color: colorName,
                  variant: styleName,
                  state: 'normal',
                ),
              );
            });

            testWidgets('pressed state', (tester) async {
              final widget = GoldenTestHelpers.wrapForGolden(
                GoldenTestHelpers.wrapWithPadding(
                  NeoCard(
                    color: color,
                    style: style,
                    onTap: () {},
                    child: const SizedBox(width: 150, height: 80),
                  ),
                ),
              );

              await tester.pumpForGolden(
                widget,
                surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeCard,
              );

              // Simulate pressed state
              await tester.pressWidget(find.byType(NeoCard));
              await tester.pump();

              await tester.expectGolden(
                GoldenTestHelpers.goldenPath(
                  widget: 'neo_card',
                  color: colorName,
                  variant: styleName,
                  state: 'pressed',
                ),
              );
            });

            testWidgets('disabled state', (tester) async {
              final widget = GoldenTestHelpers.wrapForGolden(
                GoldenTestHelpers.wrapWithPadding(
                  NeoCard(
                    color: color,
                    style: style,
                    enabled: false,
                    child: const SizedBox(width: 150, height: 80),
                  ),
                ),
              );

              await tester.pumpForGolden(
                widget,
                surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeCard,
              );

              await tester.expectGolden(
                GoldenTestHelpers.goldenPath(
                  widget: 'neo_card',
                  color: colorName,
                  variant: styleName,
                  state: 'disabled',
                ),
              );
            });
          });
        }
      });
    }
  });
}
