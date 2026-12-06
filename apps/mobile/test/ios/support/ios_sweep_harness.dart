import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/app/theme/umbra_theme.dart';
import 'package:umbra/l10n/app_localizations.dart';
import 'package:umbra/theme/generated/umbra_tokens.dart';
import 'package:go_router/go_router.dart';

/// The two device classes this client ships (NFR-030, apps/mobile/AGENTS.md).
///
/// The physical metrics mirror the reference handsets the design targets:
/// iPhone 15 Pro for [mobile] (393x852 pt, 59 pt top and 34 pt bottom safe
/// areas) and iPad Pro 11-inch for [tablet] (834x1194 pt, 24 pt top and
/// 20 pt bottom safe areas).
enum SweepDevice {
  mobile('mobile', Size(393, 852), 3, 59, 34),
  tablet('tablet', Size(834, 1194), 2, 24, 20);

  const SweepDevice(
    this.label,
    this.logicalSize,
    this.devicePixelRatio,
    this.safeTop,
    this.safeBottom,
  );

  final String label;
  final Size logicalSize;
  final double devicePixelRatio;
  final double safeTop;

  final double safeBottom;

  UmbraDeviceClass get tokenClass => this == SweepDevice.mobile
      ? UmbraDeviceClass.mobile
      : UmbraDeviceClass.tablet;
}

/// Loads the bundled brand fonts and the Material icon font so a captured
/// frame shows real glyphs instead of the test harness's placeholder font.
Future<void> loadSweepFonts() async {
  Future<void> load(String family, List<String> assets) async {
    final loader = FontLoader(family);
    for (final asset in assets) {
      loader.addFont(rootBundle.load(asset));
    }
    await loader.load();
  }

  await load('Newsreader', [
    'assets/fonts/Newsreader-Medium.ttf',
    'assets/fonts/Newsreader-SemiBold.ttf',
  ]);
  await load('Inter', [
    'assets/fonts/Inter-Regular.ttf',
    'assets/fonts/Inter-Medium.ttf',
    'assets/fonts/Inter-SemiBold.ttf',
  ]);
  await load('JetBrains Mono', [
    'assets/fonts/JetBrainsMono-Regular.ttf',
    'assets/fonts/JetBrainsMono-Medium.ttf',
  ]);

  final icons = _materialIconsFont();
  if (icons != null) {
    final loader = FontLoader('MaterialIcons')
      ..addFont(Future.value(ByteData.sublistView(icons)));
    await loader.load();
  }
}

Uint8List? _materialIconsFont() {
  final candidates = <String>[
    if (Platform.environment['FLUTTER_ROOT'] case final root?)
      '$root/bin/cache/artifacts/material_fonts/MaterialIcons-Regular.otf',
    _ascend(File(Platform.resolvedExecutable), 'bin/cache/artifacts/material_fonts/MaterialIcons-Regular.otf'),
  ];
  for (final path in candidates) {
    final file = File(path);
    if (file.existsSync()) {
      return file.readAsBytesSync();
    }
  }
  return null;
}

String _ascend(File start, String relative) {
  var directory = start.parent;
  for (var i = 0; i < 8; i++) {
    final candidate = '${directory.path}/$relative';
    if (File(candidate).existsSync()) {
      return candidate;
    }
    directory = directory.parent;
  }
  return '';
}

/// Pumps a fixed number of frames without waiting on periodic timers.
Future<void> pumpSweepFrames(WidgetTester tester, [int count = 12]) async {
  for (var index = 0; index < count; index++) {
    await tester.pump(const Duration(milliseconds: 20));
  }
}

/// Sets the iOS view metrics and platform for one capture, and restores them
/// afterwards.
void installIosView(WidgetTester tester, SweepDevice device) {
  debugDefaultTargetPlatformOverride = TargetPlatform.iOS;
  tester.view.devicePixelRatio = device.devicePixelRatio;
  tester.view.physicalSize = device.logicalSize * device.devicePixelRatio;
  tester.view.padding = FakeViewPadding(
    top: device.safeTop * device.devicePixelRatio,
    bottom: device.safeBottom * device.devicePixelRatio,
  );
  tester.view.viewPadding = FakeViewPadding(
    top: device.safeTop * device.devicePixelRatio,
    bottom: device.safeBottom * device.devicePixelRatio,
  );
  addTearDown(tester.view.reset);
}

/// Runs a sweep body with the iOS platform installed and always restores the
/// platform override before the test ends; the framework checks that debug
/// variable before it runs teardowns.
Future<void> runSweep(
  WidgetTester tester,
  SweepDevice device,
  Future<void> Function() body,
) async {
  installIosView(tester, device);
  try {
    await body();
  } finally {
    debugDefaultTargetPlatformOverride = null;
  }
}

/// Wraps a screen in the generated theme for the device class and colour mode.
Widget sweepApp(
  Widget home, {
  required SweepDevice device,
  required bool dark,
  double textScale = 1,
}) {
  final theme = dark
      ? UmbraTheme.dark(device.tokenClass)
      : UmbraTheme.light(device.tokenClass);
  return MaterialApp(
    theme: theme,
    debugShowCheckedModeBanner: false,
    localizationsDelegates: AppLocalizations.localizationsDelegates,
    supportedLocales: AppLocalizations.supportedLocales,
    builder: (context, child) => MediaQuery(
      data: MediaQuery.of(context).copyWith(
        textScaler: TextScaler.linear(textScale),
        platformBrightness: dark ? Brightness.dark : Brightness.light,
      ),
      child: child!,
    ),
    home: home,
  );
}

/// The routed equivalent for screens that read [GoRouterState] or push.
Widget sweepRouterApp(
  GoRouter router, {
  required SweepDevice device,
  required bool dark,
  double textScale = 1,
}) {
  final theme = dark
      ? UmbraTheme.dark(device.tokenClass)
      : UmbraTheme.light(device.tokenClass);
  return MaterialApp.router(
    routerConfig: router,
    theme: theme,
    debugShowCheckedModeBanner: false,
    localizationsDelegates: AppLocalizations.localizationsDelegates,
    supportedLocales: AppLocalizations.supportedLocales,
    builder: (context, child) => MediaQuery(
      data: MediaQuery.of(context).copyWith(
        textScaler: TextScaler.linear(textScale),
        platformBrightness: dark ? Brightness.dark : Brightness.light,
      ),
      child: child!,
    ),
  );
}

/// Captures the rendered frame as a PNG under tests/mobile/sweep.
Future<void> captureSweep(
  WidgetTester tester,
  String name, {
  required SweepDevice device,
  required bool dark,
}) async {
  // Writing frames is an explicit evidence run, not a CI side effect.
  if (Platform.environment['UMBRA_SWEEP_CAPTURE'] != '1') {
    return;
  }
  final boundary = tester.firstRenderObject<RenderRepaintBoundary>(
    find.byKey(sweepCaptureKey),
  );
  final bytes = await tester.runAsync(() async {
    final image = await boundary.toImage(pixelRatio: 2);
    final data = await image.toByteData(format: ui.ImageByteFormat.png);
    image.dispose();
    return data;
  });
  final directory = Directory(
    '../../tests/mobile/sweep/${device.label}/${dark ? 'dark' : 'light'}',
  )..createSync(recursive: true);
  File('${directory.path}/$name.png')
      .writeAsBytesSync(bytes!.buffer.asUint8List());
}

/// The root repaint boundary every capture reads.
const sweepCaptureKey = ValueKey<String>('ios-sweep-capture');
