import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../core/widgets/umbra_scaffold.dart';
import '../../core/widgets/umbra_state_views.dart';
import '../../l10n/app_localizations.dart';
import '../router/feature_module.dart';

/// The calm placeholder a shell tab shows until its feature screens land.
///
/// Activity (Screen 15) is the Phase 1 tab without a screen; its empty state
/// explains that nothing has been acted on and offers the way back to Home.
/// The other tabs reuse their declared empty copy so a missing screen never
/// renders a blank container.
class ShellTabFallback extends StatelessWidget {
  const ShellTabFallback({super.key, required this.tab});

  final AppShellTab tab;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);

    final (icon, headline, body, actionLabel, destination) = switch (tab) {
      AppShellTab.home => (
        Icons.home_outlined,
        l10n.homeEmptyHeadline,
        l10n.homeEmptyBody,
        null,
        null,
      ),
      AppShellTab.conversations => (
        Icons.chat_bubble_outline,
        l10n.conversationsEmptyHeadline,
        l10n.conversationsEmptyBody,
        l10n.conversationsEmptyAction,
        AppShellTab.friends,
      ),
      AppShellTab.friends => (
        Icons.people_outline,
        l10n.friendsEmptyHeadline,
        l10n.friendsEmptyBody,
        null,
        null,
      ),
      AppShellTab.activity => (
        Icons.history,
        l10n.activityEmptyHeadline,
        l10n.activityEmptyBody,
        l10n.activityEmptyAction,
        AppShellTab.home,
      ),
    };

    return UmbraScaffold(
      body: UmbraEmptyState(
        icon: icon,
        headline: headline,
        body: body,
        actionLabel: actionLabel,
        onAction: destination == null
            ? null
            : () => context.go(destination.path),
      ),
    );
  }
}
