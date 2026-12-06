import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/friend_requests_controller.dart';
import '../data/friends_format.dart';
import '../data/friends_models.dart';
import '../friends_routes.dart';
import 'widgets/consent_choice.dart';
import 'widgets/request_card.dart';
import 'widgets/screen_lead.dart';

/// Screen 10: decide the consent scope for a pending friendship.
///
/// The consent choice owns the screen with one-time consent selected by
/// default (`docs/Umbra/screens/10-friend-requests.md`); the request card and
/// the disclosure sheet support it. Decisions are sent through the controller
/// and never written from a widget.
class FriendRequestsScreen extends ConsumerStatefulWidget {
  const FriendRequestsScreen({super.key});

  @override
  ConsumerState<FriendRequestsScreen> createState() =>
      _FriendRequestsScreenState();
}

class _FriendRequestsScreenState extends ConsumerState<FriendRequestsScreen> {
  String? _closedName;
  FriendActionFailure? _actionFailure;

  void _back(BuildContext context) {
    final router = GoRouter.maybeOf(context);
    if (router == null) {
      return;
    }
    if (router.canPop()) {
      router.pop();
    } else {
      router.go(FriendsRoutes.friends);
    }
  }

  Future<void> _accept(FriendshipListItem item, String consent) async {
    setState(() {
      _closedName = null;
      _actionFailure = null;
    });
    final failure = await ref
        .read(friendRequestsControllerProvider.notifier)
        .accept(item.friendship.id, consent);
    if (!mounted) {
      return;
    }
    if (failure != null) {
      setState(() => _actionFailure = failure);
    }
  }

  Future<void> _decline(FriendshipListItem item) async {
    final name = item.counterpart.displayName;
    setState(() {
      _closedName = null;
      _actionFailure = null;
    });
    final failure = await ref
        .read(friendRequestsControllerProvider.notifier)
        .decline(item.friendship.id);
    if (!mounted) {
      return;
    }
    if (failure != null) {
      setState(() => _actionFailure = failure);
    } else {
      setState(() => _closedName = name);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final state = ref.watch(friendRequestsControllerProvider);

    return UmbraScaffold(
      appBar: UmbraAppBar(
        title: l10n.requestsTitle,
        leading: IconButton(
          tooltip: l10n.requestsBack,
          icon: const BackButtonIcon(),
          onPressed: () => _back(context),
        ),
      ),
      body: _RequestsBody(
        state: state,
        closedName: _closedName,
        actionFailure: _actionFailure,
        onAccept: _accept,
        onDecline: _decline,
        onRetry: () => ref.invalidate(friendRequestsControllerProvider),
        onBack: () => _back(context),
      ),
    );
  }
}

class _RequestsBody extends StatelessWidget {
  const _RequestsBody({
    required this.state,
    required this.closedName,
    required this.actionFailure,
    required this.onAccept,
    required this.onDecline,
    required this.onRetry,
    required this.onBack,
  });

  final AsyncValue<FriendRequestsData> state;
  final String? closedName;
  final FriendActionFailure? actionFailure;
  final Future<void> Function(FriendshipListItem item, String consent) onAccept;
  final Future<void> Function(FriendshipListItem item) onDecline;
  final VoidCallback onRetry;
  final VoidCallback onBack;

  @override
  Widget build(BuildContext context) {
    final data = state.value;
    if (data == null) {
      if (state.hasError) {
        return _RequestsError(onRetry: onRetry);
      }
      return const _RequestsLoading();
    }

    return _RequestsContent(
      data: data,
      closedName: closedName,
      actionFailure: actionFailure,
      onAccept: onAccept,
      onDecline: onDecline,
      onRetry: onRetry,
      onBack: onBack,
    );
  }
}

class _RequestsContent extends StatelessWidget {
  const _RequestsContent({
    required this.data,
    required this.closedName,
    required this.actionFailure,
    required this.onAccept,
    required this.onDecline,
    required this.onRetry,
    required this.onBack,
  });

  final FriendRequestsData data;
  final String? closedName;
  final FriendActionFailure? actionFailure;
  final Future<void> Function(FriendshipListItem item, String consent) onAccept;
  final Future<void> Function(FriendshipListItem item) onDecline;
  final VoidCallback onRetry;
  final VoidCallback onBack;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final deviceClass = umbraDeviceClassForWidth(
      MediaQuery.sizeOf(context).width,
    );
    final wide =
        deviceClass == UmbraDeviceClass.tablet ||
        deviceClass == UmbraDeviceClass.desktop;

    final notices = <Widget>[
      if (data.offline)
        UmbraInlineNotice(
          message: l10n.requestsOfflineNotice,
          tone: UmbraNoticeTone.info,
          liveRegion: true,
        ),
      if (data.error)
        UmbraInlineNotice(
          message: l10n.requestsLoadError,
          tone: UmbraNoticeTone.danger,
          actionLabel: l10n.retryLabel,
          onAction: onRetry,
          liveRegion: true,
        ),
      if (closedName != null) _ClosedNotice(name: closedName!),
      if (actionFailure != null)
        UmbraInlineNotice(
          message: requestsFailureMessage(l10n, actionFailure!),
          tone: UmbraNoticeTone.danger,
          liveRegion: true,
        ),
    ];

    final incoming = data.incoming;
    final outgoing = data.outgoing;
    final hasRequests = incoming.isNotEmpty || outgoing.isNotEmpty;

    if (!hasRequests) {
      return ListView(
        padding: EdgeInsets.fromLTRB(
          spacing.space5,
          spacing.space4,
          spacing.space5,
          spacing.space6,
        ),
        children: [
          ScreenLead(text: l10n.requestsSubtitle),
          SizedBox(height: spacing.space4),
          for (final notice in notices) ...[
            notice,
            SizedBox(height: spacing.space4),
          ],
          if (!data.error)
            UmbraEmptyState(
              icon: Icons.mark_email_read_outlined,
              headline: l10n.requestsEmptyTitle,
              body: l10n.requestsEmptyBody,
              actionLabel: l10n.requestsEmptyAction,
              onAction: onBack,
            ),
        ],
      );
    }

    return ListView(
      padding: EdgeInsets.fromLTRB(
        spacing.space5,
        spacing.space4,
        spacing.space5,
        spacing.space6,
      ),
      children: [
        ScreenLead(text: l10n.requestsSubtitle),
        SizedBox(height: spacing.space4),
        for (final notice in notices) ...[
          notice,
          SizedBox(height: spacing.space4),
        ],
        for (final item in incoming) ...[
          _IncomingDecision(
            item: item,
            wide: wide,
            offline: data.offline,
            deciding: data.decidingId == item.friendship.id,
            onAccept: onAccept,
            onDecline: onDecline,
          ),
          SizedBox(height: spacing.space6),
        ],
        if (outgoing.isNotEmpty) ...[
          UmbraSectionHeader(title: l10n.requestsOutgoingHeading),
          SizedBox(height: spacing.space3),
          for (var index = 0; index < outgoing.length; index++) ...[
            if (index > 0) SizedBox(height: spacing.space3),
            RequestCard(
              name: outgoing[index].counterpart.displayName,
              headline: l10n.requestsOutgoing(
                outgoing[index].counterpart.displayName,
              ),
              body: l10n.requestsOutgoingBody,
              badgeLabel: l10n.requestsOutgoingBadge,
              badgeTone: UmbraBadgeTone.neutral,
              badgeIcon: Icons.hourglass_empty_rounded,
            ),
          ],
        ],
      ],
    );
  }
}

class _IncomingDecision extends StatefulWidget {
  const _IncomingDecision({
    required this.item,
    required this.wide,
    required this.offline,
    required this.deciding,
    required this.onAccept,
    required this.onDecline,
  });

  final FriendshipListItem item;
  final bool wide;
  final bool offline;
  final bool deciding;
  final Future<void> Function(FriendshipListItem item, String consent) onAccept;
  final Future<void> Function(FriendshipListItem item) onDecline;

  @override
  State<_IncomingDecision> createState() => _IncomingDecisionState();
}

class _IncomingDecisionState extends State<_IncomingDecision> {
  String _selected = 'one_time';

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final name = widget.item.counterpart.displayName;
    final enabled = !widget.offline && !widget.deciding;

    final card = RequestCard(
      name: name,
      headline: l10n.requestsIncoming(name),
      body: l10n.requestsIncomingBody,
      badgeLabel: l10n.requestsIncomingBadge,
      badgeTone: UmbraBadgeTone.info,
      badgeIcon: Icons.mark_email_unread_outlined,
      detailsLabel: l10n.requestsDetailsTrigger,
      onDetails: () => showConsentDetailsSheet(context),
    );

    final decision = Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        ConsentChoice(
          selected: _selected,
          enabled: enabled,
          onChanged: (value) => setState(() => _selected = value),
        ),
        SizedBox(height: spacing.space4),
        UmbraButton(
          label: consentAcceptLabel(l10n, _selected),
          onPressed: enabled
              ? () => widget.onAccept(widget.item, _selected)
              : null,
          loading: widget.deciding,
          expand: true,
        ),
        SizedBox(height: spacing.space2),
        UmbraButton(
          label: l10n.requestsDecline,
          variant: UmbraButtonVariant.ghost,
          onPressed: enabled ? () => widget.onDecline(widget.item) : null,
          expand: true,
        ),
      ],
    );

    if (widget.wide) {
      return Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(flex: 2, child: card),
          SizedBox(width: spacing.space5),
          Expanded(flex: 3, child: decision),
        ],
      );
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        card,
        SizedBox(height: spacing.space5),
        decision,
      ],
    );
  }
}

class _ClosedNotice extends StatelessWidget {
  const _ClosedNotice({required this.name});

  final String name;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    return Semantics(
      container: true,
      liveRegion: true,
      child: UmbraSurface(
        tone: UmbraSurfaceTone.secondary,
        padding: EdgeInsets.all(spacing.space4),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(
              Icons.check_circle_outline,
              size: sizing.iconMd,
              color: colors.sage700,
            ),
            SizedBox(width: spacing.space3),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    l10n.requestsClosed(name),
                    style: type.bodyLg.copyWith(color: colors.textPrimary),
                  ),
                  SizedBox(height: spacing.space1),
                  Text(
                    l10n.requestsClosedBody,
                    style: type.body.copyWith(color: colors.textSecondary),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _RequestsLoading extends StatelessWidget {
  const _RequestsLoading();

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;

    return ListView(
      padding: EdgeInsets.all(spacing.space5),
      children: [
        Semantics(
          container: true,
          label: l10n.requestsLoading,
          child: ExcludeSemantics(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                UmbraSurface(
                  tone: UmbraSurfaceTone.secondary,
                  padding: EdgeInsets.all(spacing.space4),
                  child: Row(
                    children: [
                      UmbraSkeleton(
                        width: sizing.buttonHeight,
                        height: sizing.buttonHeight,
                        borderRadius: UmbraRadii.full,
                      ),
                      SizedBox(width: spacing.space3),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            UmbraSkeleton(height: spacing.space3),
                            SizedBox(height: spacing.space2),
                            UmbraSkeleton(height: spacing.space2),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
                SizedBox(height: spacing.space5),
                for (var index = 0; index < 3; index++) ...[
                  if (index > 0) SizedBox(height: spacing.space2),
                  UmbraSkeleton(height: sizing.inputHeight),
                ],
                SizedBox(height: spacing.space4),
                UmbraSkeleton(height: sizing.buttonHeight),
              ],
            ),
          ),
        ),
      ],
    );
  }
}

class _RequestsError extends StatelessWidget {
  const _RequestsError({required this.onRetry});

  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    return Padding(
      padding: EdgeInsets.all(spacing.space5),
      child: UmbraErrorState(
        headline: l10n.requestsTitle,
        body: l10n.requestsLoadError,
        retryLabel: l10n.retryLabel,
        onRetry: onRetry,
      ),
    );
  }
}
