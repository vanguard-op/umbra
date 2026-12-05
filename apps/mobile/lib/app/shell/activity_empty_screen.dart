import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../core/widgets/umbra_state_views.dart';
import '../../l10n/app_localizations.dart';
import '../router/app_route.dart';

/// The Activity tab before FEAT-008 ships its Action Log.
///
/// Phase 1 declares a real empty state here rather than the Phase 2 list
/// (Screen 15, phase scope call).
class ActivityEmptyScreen extends StatelessWidget {
  const ActivityEmptyScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return SafeArea(
      child: UmbraEmptyState(
        icon: Icons.history_toggle_off,
        headline: l10n.activityEmptyHeadline,
        body: l10n.activityEmptyBody,
        actionLabel: l10n.activityEmptyAction,
        onAction: () => context.go(AppRoute.home.path),
      ),
    );
  }
}
