import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:url_launcher/url_launcher.dart';

/// Opens the privacy contact. Tests replace it with a recorder so no platform
/// channel is touched.
typedef PrivacyContactLauncher = Future<bool> Function(Uri uri);

/// The contact path Screen 24 opens when the owner requests a data copy
/// (FEAT-015). A failed launch leaves the screen showing the address.
final privacyContactLauncherProvider = Provider<PrivacyContactLauncher>(
  (ref) => launchUrl,
);
