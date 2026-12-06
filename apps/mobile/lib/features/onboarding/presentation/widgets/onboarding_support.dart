import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../../l10n/app_localizations.dart';

/// Opens the support mailbox named by the localization bundle.
///
/// The onboarding error states keep the support affordance as a quiet ghost
/// link; when the platform cannot open a mail client the address is shown so
/// the owner can still reach it.
Future<void> openOnboardingSupport(BuildContext context) async {
  final l10n = AppLocalizations.of(context);
  final messenger = ScaffoldMessenger.of(context);
  final uri = Uri(scheme: 'mailto', path: l10n.supportEmail);
  final opened = await launchUrl(uri);
  if (!opened) {
    messenger.showSnackBar(SnackBar(content: Text(l10n.supportEmail)));
  }
}
