import 'package:flutter/material.dart';

import '../../l10n/app_localizations.dart';

/// The app shell's home route.
///
/// It introduces the product with the framework's default type and colour
/// theme; the generated design tokens replace the defaults in a later phase.
class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final textTheme = Theme.of(context).textTheme;

    return Scaffold(
      body: SafeArea(
        child: Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Semantics(
                header: true,
                child: Text(l10n.appName, style: textTheme.displaySmall),
              ),
              Text(
                l10n.homeTagline,
                style: textTheme.bodyLarge,
                textAlign: TextAlign.center,
              ),
            ],
          ),
        ),
      ),
    );
  }
}
