import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../core/widgets/umbra_state_views.dart';
import '../../l10n/app_localizations.dart';
import '../router/app_route.dart';
import '../router/feature_module.dart';
import 'activity_empty_screen.dart';

/// The shell body before a feature contributes its tab screen.
///
/// Home, Conversations, and Friends carry their declared empty state; the
/// feature modules replace these with loaded content. Activity stays here until
/// FEAT-008 (Phase 2).
class ShellTabFallback extends StatelessWidget {
  const ShellTabFallback({super.key, required this.tab});

  final AppShellTab tab;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return switch (tab) {
      AppShellTab.home => SafeArea(
        child: UmbraEmptyState(
          icon: Icons.nights_stay_outlined,
          headline: l10n.homeEmptyHeadline,
          body: l10n.homeEmptyBody,
        ),
      ),
      AppShellTab.conversations => SafeArea(
        child: UmbraEmptyState(
          icon: Icons.chat_bubble_outline,
          headline: l10n.conversationsEmptyHeadline,
          body: l10n.conversationsEmptyBody,
          actionLabel: l10n.conversationsEmptyAction,
          onAction: () => context.go(AppRoute.friends.path),
        ),
      ),
      AppShellTab.friends => SafeArea(
        child: UmbraEmptyState(
          icon: Icons.person_add_alt,
          headline: l10n.friendsEmptyHeadline,
          body: l10n.friendsEmptyBody,
        ),
      ),
      AppShellTab.activity => const ActivityEmptyScreen(),
    };
  }
}
