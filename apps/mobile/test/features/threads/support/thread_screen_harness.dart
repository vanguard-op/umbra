import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/app/theme/umbra_theme.dart';
import 'package:umbra/core/api/api_models.dart';
import 'package:umbra/l10n/app_localizations.dart';
import 'package:umbra/theme/generated/umbra_tokens.dart';

User threadOwner({
  String id = 'user-1',
  String displayName = 'Dana Whitfield',
}) {
  return User(
    id: id,
    displayName: displayName,
    email: 'dana@example.com',
    locale: 'en',
    role: 'owner',
    ageAttestedAt: DateTime.utc(2026, 1, 1),
    status: 'active',
    createdAt: DateTime.utc(2026, 1, 1),
  );
}

ThemeData threadTheme(Brightness brightness, double width) {
  final device = umbraDeviceClassForWidth(width);
  return brightness == Brightness.dark
      ? UmbraTheme.dark(device)
      : UmbraTheme.light(device);
}

Widget threadApp(
  Widget child, {
  required ThemeData theme,
  double textScale = 1,
}) {
  return MaterialApp(
    theme: theme,
    builder: textScale == 1
        ? null
        : (context, child) => MediaQuery(
            data: MediaQuery.of(context)
                .copyWith(textScaler: TextScaler.linear(textScale)),
            child: child!,
          ),
    localizationsDelegates: AppLocalizations.localizationsDelegates,
    supportedLocales: AppLocalizations.supportedLocales,
    home: child,
  );
}

void setThreadViewport(
  WidgetTester tester, {
  Size size = const Size(390, 844),
}) {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);
}
