import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kifekwaapp/core/theme/app_colors.dart';
import 'package:kifekwaapp/core/widgets/bottom_sheet.dart';

import 'helpers/golden_test_helpers.dart';

void main() {
  group('NeoBottomSheet Golden Tests', () {
    group('With handle', () {
      testWidgets('cream background', (tester) async {
        final widget = GoldenTestHelpers.wrapForGolden(
          Align(
            alignment: Alignment.bottomCenter,
            child: NeoBottomSheet(
              showHandle: true,
              backgroundColor: AppColors.cream,
              child: const SizedBox(
                height: 200,
                child: Center(
                  child: Text('Bottom Sheet Content'),
                ),
              ),
            ),
          ),
        );

        await tester.pumpForGolden(
          widget,
          surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeBottomSheet,
        );

        await tester.expectGolden(
          GoldenTestHelpers.goldenPathSimple(
            widget: 'bottom_sheet',
            variant: 'with_handle_cream',
            state: 'normal',
          ),
        );
      });

      testWidgets('white background', (tester) async {
        final widget = GoldenTestHelpers.wrapForGolden(
          Align(
            alignment: Alignment.bottomCenter,
            child: NeoBottomSheet(
              showHandle: true,
              backgroundColor: AppColors.white,
              child: const SizedBox(
                height: 200,
                child: Center(
                  child: Text('Bottom Sheet Content'),
                ),
              ),
            ),
          ),
        );

        await tester.pumpForGolden(
          widget,
          surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeBottomSheet,
        );

        await tester.expectGolden(
          GoldenTestHelpers.goldenPathSimple(
            widget: 'bottom_sheet',
            variant: 'with_handle_white',
            state: 'normal',
          ),
        );
      });

      testWidgets('colored background', (tester) async {
        final widget = GoldenTestHelpers.wrapForGolden(
          Align(
            alignment: Alignment.bottomCenter,
            child: NeoBottomSheet(
              showHandle: true,
              backgroundColor: AppColors.lavender,
              child: const SizedBox(
                height: 200,
                child: Center(
                  child: Text('Bottom Sheet Content'),
                ),
              ),
            ),
          ),
        );

        await tester.pumpForGolden(
          widget,
          surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeBottomSheet,
        );

        await tester.expectGolden(
          GoldenTestHelpers.goldenPathSimple(
            widget: 'bottom_sheet',
            variant: 'with_handle_colored',
            state: 'normal',
          ),
        );
      });
    });

    group('Without handle', () {
      testWidgets('cream background', (tester) async {
        final widget = GoldenTestHelpers.wrapForGolden(
          Align(
            alignment: Alignment.bottomCenter,
            child: NeoBottomSheet(
              showHandle: false,
              backgroundColor: AppColors.cream,
              child: const SizedBox(
                height: 200,
                child: Center(
                  child: Text('Bottom Sheet Content'),
                ),
              ),
            ),
          ),
        );

        await tester.pumpForGolden(
          widget,
          surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeBottomSheet,
        );

        await tester.expectGolden(
          GoldenTestHelpers.goldenPathSimple(
            widget: 'bottom_sheet',
            variant: 'without_handle_cream',
            state: 'normal',
          ),
        );
      });

      testWidgets('white background', (tester) async {
        final widget = GoldenTestHelpers.wrapForGolden(
          Align(
            alignment: Alignment.bottomCenter,
            child: NeoBottomSheet(
              showHandle: false,
              backgroundColor: AppColors.white,
              child: const SizedBox(
                height: 200,
                child: Center(
                  child: Text('Bottom Sheet Content'),
                ),
              ),
            ),
          ),
        );

        await tester.pumpForGolden(
          widget,
          surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeBottomSheet,
        );

        await tester.expectGolden(
          GoldenTestHelpers.goldenPathSimple(
            widget: 'bottom_sheet',
            variant: 'without_handle_white',
            state: 'normal',
          ),
        );
      });

      testWidgets('colored background', (tester) async {
        final widget = GoldenTestHelpers.wrapForGolden(
          Align(
            alignment: Alignment.bottomCenter,
            child: NeoBottomSheet(
              showHandle: false,
              backgroundColor: AppColors.skyBlue,
              child: const SizedBox(
                height: 200,
                child: Center(
                  child: Text('Bottom Sheet Content'),
                ),
              ),
            ),
          ),
        );

        await tester.pumpForGolden(
          widget,
          surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeBottomSheet,
        );

        await tester.expectGolden(
          GoldenTestHelpers.goldenPathSimple(
            widget: 'bottom_sheet',
            variant: 'without_handle_colored',
            state: 'normal',
          ),
        );
      });
    });
  });
}
