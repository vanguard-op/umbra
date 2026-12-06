import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../data/connections_models.dart';

/// The providers Screen 14 always renders a card for, in order.
const connectionProviders = <String>['google', 'microsoft', 'stripe'];

String connectionProviderLabel(AppLocalizations l10n, String provider) {
  return switch (provider) {
    'google' => l10n.connectionsProviderGoogle,
    'microsoft' => l10n.connectionsProviderMicrosoft,
    'stripe' => l10n.connectionsProviderStripe,
    _ => provider,
  };
}

String connectionStatusLabel(AppLocalizations l10n, ConnectionView? grant) {
  if (grant == null) {
    return l10n.connectionsStatusDisconnected;
  }
  if (grant.isActive) {
    return l10n.connectionsStatusActive;
  }
  return l10n.connectionsStatusReconnect;
}

UmbraBadgeTone connectionStatusTone(ConnectionView? grant) {
  if (grant == null) {
    return UmbraBadgeTone.neutral;
  }
  return grant.isActive ? UmbraBadgeTone.success : UmbraBadgeTone.warning;
}

IconData connectionStatusIcon(ConnectionView? grant) {
  if (grant == null) {
    return Icons.link_off;
  }
  return grant.isActive ? Icons.check_circle_outline : Icons.sync_problem;
}

/// The human labels for the contract's space-separated scope string.
///
/// Known email and calendar scopes are grouped into one plain-language line
/// each; a scope this build does not recognise becomes the single "Additional
/// access" label instead of showing a raw provider token.
List<String> connectionScopeLabels(
  AppLocalizations l10n,
  ConnectionView grant,
) {
  var mail = false;
  var calendar = false;
  var payments = false;
  var refunds = false;
  var other = false;
  for (final scope in grant.scopeList) {
    final normalized = scope.toLowerCase();
    if (normalized.contains('mail') || normalized.contains('email')) {
      mail = true;
    } else if (normalized.contains('calendar')) {
      calendar = true;
    } else if (normalized.contains('refund')) {
      refunds = true;
    } else if (normalized.contains('payment') ||
        normalized.contains('charge') ||
        normalized.contains('card')) {
      payments = true;
    } else {
      other = true;
    }
  }
  return [
    if (mail) l10n.connectionsScopeMail,
    if (calendar) l10n.connectionsScopeCalendar,
    if (payments) l10n.connectionsScopePayments,
    if (refunds) l10n.connectionsScopeRefunds,
    if (other) l10n.connectionsScopeUnknown,
  ];
}

String connectionDateLabel(AppLocalizations l10n, DateTime time) {
  return DateFormat.yMMMd(l10n.localeName).format(time.toLocal());
}

/// The confirmed revocation copy: it names the actions that stop for the
/// scopes this grant actually carries (Screen 14 Disconnect confirmation).
String connectionDisconnectBody(
  AppLocalizations l10n,
  String provider,
  ConnectionView grant,
) {
  var mail = false;
  var calendar = false;
  var payments = false;
  for (final scope in grant.scopeList) {
    final normalized = scope.toLowerCase();
    if (normalized.contains('mail') || normalized.contains('email')) {
      mail = true;
    } else if (normalized.contains('calendar')) {
      calendar = true;
    } else if (normalized.contains('payment') ||
        normalized.contains('charge') ||
        normalized.contains('card') ||
        normalized.contains('refund')) {
      payments = true;
    }
  }
  if (mail && calendar) {
    return l10n.connectionsDisconnectStopBoth(provider);
  }
  if (mail) {
    return l10n.connectionsDisconnectStopMail(provider);
  }
  if (calendar) {
    return l10n.connectionsDisconnectStopCalendar(provider);
  }
  if (payments) {
    return l10n.connectionsDisconnectStopPayments(provider);
  }
  return l10n.connectionsDisconnectStopGeneric(provider);
}
