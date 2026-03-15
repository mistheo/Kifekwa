import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kifekwaapp/core/theme/app_colors.dart';
import 'package:kifekwaapp/core/widgets/neo_button.dart';
import 'package:kifekwaapp/core/widgets/neo_dialog.dart';

import 'helpers/golden_test_helpers.dart';

void main() {
  // NOTE: Ces tests sont ignorés car NeoDialog utilise GoogleFonts
  // qui ne peut pas charger les polices en environnement de test.
  // Pour les activer, il faut bundler les polices statiques dans assets/google_fonts/
  //
  // Voir: https://pub.dev/packages/google_fonts#bundling-fonts-when-releasing
  group('NeoDialog Golden Tests', skip: 'Requires GoogleFonts bundled fonts', () {
    testWidgets('title only', (tester) async {
      final widget = GoldenTestHelpers.wrapForGolden(
        const Center(
          child: NeoDialog(
            title: 'Dialog Title',
          ),
        ),
      );

      await tester.pumpForGolden(
        widget,
        surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeDialog,
      );

      await tester.expectGolden(
        GoldenTestHelpers.goldenPathSimple(
          widget: 'neo_dialog',
          variant: 'title_only',
          state: 'normal',
        ),
      );
    });

    testWidgets('title and content', (tester) async {
      final widget = GoldenTestHelpers.wrapForGolden(
        const Center(
          child: NeoDialog(
            title: 'Confirmation',
            content: Text(
              'Are you sure you want to continue with this action?',
              textAlign: TextAlign.center,
            ),
          ),
        ),
      );

      await tester.pumpForGolden(
        widget,
        surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeDialog,
      );

      await tester.expectGolden(
        GoldenTestHelpers.goldenPathSimple(
          widget: 'neo_dialog',
          variant: 'title_content',
          state: 'normal',
        ),
      );
    });

    testWidgets('title, content and 1 action', (tester) async {
      final widget = GoldenTestHelpers.wrapForGolden(
        Center(
          child: NeoDialog(
            title: 'Information',
            content: const Text(
              'This is an informational message.',
              textAlign: TextAlign.center,
            ),
            actions: [
              NeoButton(
                label: 'OK',
                color: AppColors.skyBlue,
                size: NeoButtonSize.small,
                onPressed: () {},
              ),
            ],
          ),
        ),
      );

      await tester.pumpForGolden(
        widget,
        surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeDialog,
      );

      await tester.expectGolden(
        GoldenTestHelpers.goldenPathSimple(
          widget: 'neo_dialog',
          variant: 'title_content_1action',
          state: 'normal',
        ),
      );
    });

    testWidgets('title, content and 2 actions', (tester) async {
      final widget = GoldenTestHelpers.wrapForGolden(
        Center(
          child: NeoDialog(
            title: 'Delete Item?',
            content: const Text(
              'This action cannot be undone.',
              textAlign: TextAlign.center,
            ),
            actions: [
              NeoButton(
                label: 'Cancel',
                color: AppColors.white,
                size: NeoButtonSize.small,
                onPressed: () {},
              ),
              NeoButton(
                label: 'Delete',
                color: AppColors.coral,
                size: NeoButtonSize.small,
                onPressed: () {},
              ),
            ],
          ),
        ),
      );

      await tester.pumpForGolden(
        widget,
        surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeDialog,
      );

      await tester.expectGolden(
        GoldenTestHelpers.goldenPathSimple(
          widget: 'neo_dialog',
          variant: 'title_content_2actions',
          state: 'normal',
        ),
      );
    });

    testWidgets('confirm dialog style', (tester) async {
      final widget = GoldenTestHelpers.wrapForGolden(
        Center(
          child: NeoDialog(
            title: 'Confirm Action',
            content: const Padding(
              padding: EdgeInsets.only(bottom: 8),
              child: Text(
                'Are you sure you want to proceed?',
                textAlign: TextAlign.center,
              ),
            ),
            actions: [
              NeoButton(
                label: 'No',
                color: AppColors.white,
                size: NeoButtonSize.small,
                onPressed: () {},
              ),
              NeoButton(
                label: 'Yes',
                color: AppColors.success,
                size: NeoButtonSize.small,
                onPressed: () {},
              ),
            ],
          ),
        ),
      );

      await tester.pumpForGolden(
        widget,
        surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeDialog,
      );

      await tester.expectGolden(
        GoldenTestHelpers.goldenPathSimple(
          widget: 'neo_dialog',
          variant: 'confirm_style',
          state: 'normal',
        ),
      );
    });

    testWidgets('alert dialog style', (tester) async {
      final widget = GoldenTestHelpers.wrapForGolden(
        Center(
          child: NeoDialog(
            title: 'Error',
            content: const Padding(
              padding: EdgeInsets.only(bottom: 8),
              child: Text(
                'An error occurred. Please try again.',
                textAlign: TextAlign.center,
              ),
            ),
            actions: [
              NeoButton(
                label: 'OK',
                color: AppColors.coral,
                size: NeoButtonSize.small,
                fullWidth: true,
                onPressed: () {},
              ),
            ],
          ),
        ),
      );

      await tester.pumpForGolden(
        widget,
        surfaceSize: GoldenTestHelpers.kGoldenSurfaceSizeDialog,
      );

      await tester.expectGolden(
        GoldenTestHelpers.goldenPathSimple(
          widget: 'neo_dialog',
          variant: 'alert_style',
          state: 'normal',
        ),
      );
    });
  });
}
