import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/features/settings/presentation/widgets/settings_value_field.dart';
import 'package:umbra/theme/generated/umbra_tokens.dart';

import 'support/screen_harness.dart';
import 'support/settings_fakes.dart';
import 'support/test_fonts.dart';

/// Screen 18 declares the profile block and the notification choice as its
/// visual focus. On the mobile reference size the notification controls must
/// reach the first view (Screen 18 Visual Focus, Screen 18 Design note).
void main() {
  setUpAll(loadUmbraFonts);

  Future<void> pumpSettings(
    WidgetTester tester, {
    FakeSettingsApi? api,
    Size size = mobileFocusViewport,
    bool dark = false,
    double textScale = 1,
    bool settle = true,
  }) async {
    await pumpSettingsScreen(
      tester,
      api: api ?? FakeSettingsApi(notification: settingsPreference()),
      size: size,
      safeArea: size == mobileFocusViewport
          ? mobileFocusSafeArea
          : EdgeInsets.zero,
      deviceClass: umbraDeviceClassForWidth(size.width),
      dark: dark,
      textScale: textScale,
      settle: settle,
    );
  }

  void expectVisible(WidgetTester tester, String label) {
    final viewport = tester.getRect(find.byType(SingleChildScrollView).first);
    final rect = tester.getRect(find.text(label).first);
    expect(
      rect.bottom,
      lessThanOrEqualTo(viewport.bottom),
      reason: '$label must sit above the fold',
    );
    expect(rect.top, greaterThanOrEqualTo(viewport.top));
  }

  testWidgets('the notification controls reach the first view at 393x852', (
    tester,
  ) async {
    await pumpSettings(tester);

    for (final label in const [
      'Your profile',
      'Dana Whitfield',
      'Notifications',
      'Digest hour',
      'Delivery channels',
      'Push',
      'Email',
      'Push and email',
      'Off',
    ]) {
      expectVisible(tester, label);
    }
    expect(tester.takeException(), isNull);
  });

  testWidgets('the profile controls share one field height', (tester) async {
    await pumpSettings(tester);

    double fieldHeight(String value) => tester
        .getSize(
          find.byWidgetPredicate(
            (widget) => widget is TextField && widget.controller?.text == value,
          ),
        )
        .height;

    double pickerHeight(String value) => tester
        .getSize(
          find.descendant(
            of: find.byWidgetPredicate(
              (widget) =>
                  widget is SettingsValueField &&
                  widget.picker &&
                  widget.controller.text == value,
            ),
            matching: find.byType(InputDecorator),
          ),
        )
        .height;

    final heights = <double>[
      fieldHeight('Dana Whitfield'),
      fieldHeight('dana@example.com'),
      pickerHeight('English (US)'),
      pickerHeight('UTC'),
      pickerHeight('09:00'),
    ];

    // The display name, the read-only email, the language picker, the time
    // zone picker, and the digest picker use the same field chrome, so every
    // control owns the input height token (Screen 18 profile).
    expect(heights.toSet(), {UmbraSizing.mobile.inputHeight});
    expect(tester.takeException(), isNull);
  });

  testWidgets('a long time zone value stays on one line', (tester) async {
    await pumpSettings(
      tester,
      api: FakeSettingsApi(
        user: settingsUser(timeZone: 'Africa/Bangui'),
        notification: settingsPreference(),
      ),
    );

    final zone = tester.widget<Text>(find.text('Africa/Bangui'));
    expect(zone.maxLines, 1);
    expect(zone.overflow, TextOverflow.ellipsis);
    expect(
      tester
          .getSize(
            find.descendant(
              of: find.byWidgetPredicate(
                (widget) =>
                    widget is SettingsValueField &&
                    widget.controller.text == 'Africa/Bangui',
              ),
              matching: find.byType(InputDecorator),
            ),
          )
          .height,
      UmbraSizing.mobile.inputHeight,
    );
    expect(tester.takeException(), isNull);
  });

  testWidgets('the controls stay in view when no preference is saved', (
    tester,
  ) async {
    await pumpSettings(tester, api: FakeSettingsApi());

    expectVisible(tester, 'Notifications');
    expectVisible(tester, 'Digest hour');
    expectVisible(tester, 'Delivery channels');
    expect(tester.takeException(), isNull);
  });

  testWidgets('the focus keeps its place in dark mode', (tester) async {
    await pumpSettings(tester, dark: true);

    expectVisible(tester, 'Your profile');
    expectVisible(tester, 'Digest hour');
    expect(tester.takeException(), isNull);
  });

  testWidgets('the composition survives the largest text scale on mobile', (
    tester,
  ) async {
    await pumpSettings(tester, textScale: 2);

    expect(tester.takeException(), isNull);
    expect(find.text('Notifications'), findsOneWidget);
  });

  testWidgets('the composition survives the largest text scale on tablet', (
    tester,
  ) async {
    await pumpSettings(tester, size: const Size(900, 1000), textScale: 2);

    expect(tester.takeException(), isNull);
    expect(find.text('Notifications'), findsOneWidget);
  });
}
