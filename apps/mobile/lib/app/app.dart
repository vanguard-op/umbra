import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../l10n/app_localizations.dart';
import 'app_bootstrap.dart';
import 'router/app_router.dart';
import '../theme/generated/umbra_tokens.dart';
import 'theme/umbra_theme.dart';

/// The root widget: binds `MaterialApp.router` to the router, the generated
/// token themes for the current device class, and the cross-cutting bootstrap.
class UmbraApp extends ConsumerWidget {
  const UmbraApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final router = ref.watch(appRouterProvider);
    final width = MediaQuery.sizeOf(context).width;
    final deviceClass = umbraDeviceClassForWidth(width);

    return AppBootstrap(
      child: MaterialApp.router(
        onGenerateTitle: (context) => AppLocalizations.of(context).appName,
        theme: UmbraTheme.light(deviceClass),
        darkTheme: UmbraTheme.dark(deviceClass),
        themeMode: ThemeMode.system,
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        routerConfig: router,
        debugShowCheckedModeBanner: false,
      ),
    );
  }
}
