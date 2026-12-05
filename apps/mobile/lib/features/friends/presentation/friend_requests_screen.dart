import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_state_views.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/friend_requests_controller.dart';
import '../data/friends_format.dart';
import '../data/friends_models.dart';
import '../friends_routes.dart';
import 'friends_layout.dart';
import 'widgets/consent_choice.dart';
import 'widgets/consent_details_sheet.dart';
import 'widgets/friend_marks.dart';

/// Screen 10: Friend Requests (FEAT-003).
///
/// The consent choice owns the first view: one-time consent starts selected
/// (R-003), Accept and Decline sit directly under it, and the disclosure sheet
/// explains the scope before the owner commits. An outgoing request stays
/// visible but quiet, so waiting reads differently from needing a decision.
class FriendRequestsScreen extends ConsumerStatefulWidget {
  const FriendRequestsScreen({super.key});

  @override
  ConsumerState<FriendRequestsScreen> createState() =>
      _FriendRequestsScreenState();
}

class _FriendRequestsScreenState extends ConsumerState<FriendRequestsScreen> {
  String? _closedName;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final data = ref.watch(friendRequestsControllerProvider);
    final horizontal = friendsHorizontalInset(context);

    return Scaffold(
      appBar: AppBar(
        automaticallyImplyLeading: false,
        leading: IconButton(
          tooltip: l10n.requestsBack,
          icon: const Icon(Icons.arrow_back),
          onPressed: () => context.go(FriendsRoutes.friends),
        ),
        title: Text(l10n.requestsTitle),
      ),
      body: SafeArea(
        bottom: false,
        child: Center(
          child: ConstrainedBox(
            constraints: BoxConstraints(maxWidth: friendsContentWidth(context)),
            child: data.when(
              skipLoadingOnRefresh: true,
              loading: () => _RequestsSkeleton(horizontal: horizontal),
              error: (error, stack) => _RequestsFailure(
                horizontal: horizontal,
                onRetry: () => ref.invalidate(friendRequestsControllerProvider),
              ),
              data: (value) => _RequestsContent(
                data: value,
                horizontal: horizontal,
                closedName: _closedName,
                onDeclined: (name) {
                  if (mounted) {
                    setState(() => _closedName = name);
                  }
                },
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _RequestsContent extends ConsumerWidget {
  const _RequestsContent({
    required this.data,
    required this.horizontal,
    required this.closedName,
    required this.onDeclined,
  });

  final FriendRequestsData data;
  final double horizontal;
  final String? closedName;
  final ValueChanged<String> onDeclined;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final incoming = data.incoming;
    final outgoing = data.outgoing;
    final empty = !data.error && incoming.isEmpty && outgoing.isEmpty;

    return ListView(
      padding: EdgeInsets.fromLTRB(
        horizontal,
        space.space5,
        horizontal,
        space.space8,
      ),
      children: [
        Text(
          l10n.requestsSubtitle,
          style: tokens.typography.body.copyWith(color: colors.textSecondary),
        ),
        if (data.offline) ...[
          SizedBox(height: space.space4),
          UmbraOfflineNotice(message: l10n.requestsOfflineNotice),
        ],
        if (closedName != null) ...[
          SizedBox(height: space.space4),
          _ClosedNotice(
            name: closedName!,
            onBack: () => context.go(FriendsRoutes.friends),
          ),
        ],
        if (data.error) ...[
          SizedBox(height: space.space4),
          UmbraInlineError(
            message: l10n.requestsLoadError,
            retryLabel: l10n.retryLabel,
            onRetry: () => ref.invalidate(friendRequestsControllerProvider),
          ),
        ],
        SizedBox(height: space.space5),
        if (empty)
          _RequestsEmpty()
        else ...[
          for (final item in incoming) ...[
            FriendRequestCard(
              item: item,
              offline: data.offline,
              blocked: data.decidingId != null,
              onDeclined: onDeclined,
            ),
            SizedBox(height: space.space4),
          ],
          if (outgoing.isNotEmpty) ...[
            Semantics(
              header: true,
              child: Text(
                l10n.requestsOutgoingHeading,
                style: tokens.typography.heading2.copyWith(
                  color: colors.textPrimary,
                ),
              ),
            ),
            SizedBox(height: space.space3),
            for (final item in outgoing) ...[
              _OutgoingRequest(item: item),
              SizedBox(height: space.space3),
            ],
          ],
        ],
      ],
    );
  }
}

class FriendRequestCard extends ConsumerStatefulWidget {
  const FriendRequestCard({
    super.key,
    required this.item,
    required this.offline,
    required this.blocked,
    required this.onDeclined,
  });

  final FriendshipListItem item;
  final bool offline;
  final bool blocked;
  final ValueChanged<String> onDeclined;

  @override
  ConsumerState<FriendRequestCard> createState() => _FriendRequestCardState();
}

class _FriendRequestCardState extends ConsumerState<FriendRequestCard> {
  String _consent = 'one_time';
  bool _deciding = false;
  bool _lastAccept = true;
  FriendActionFailure? _failure;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final inset = space.space4;
    final disabled = widget.offline || widget.blocked || _deciding;
    final name = widget.item.counterpart.displayName;

    return Container(
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(UmbraRadii.lg),
        boxShadow: [...tokens.shadows.shadow1],
      ),
      child: Material(
        color: colors.surface,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(UmbraRadii.lg),
          side: BorderSide(color: colors.border),
        ),
        clipBehavior: Clip.antiAlias,
        child: Padding(
          padding: EdgeInsets.all(inset),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  FriendAvatar(displayName: name),
                  SizedBox(width: space.space3),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Semantics(
                          header: true,
                          child: Text(
                            l10n.requestsIncoming(name),
                            style: tokens.typography.heading2.copyWith(
                              color: colors.textPrimary,
                            ),
                          ),
                        ),
                        SizedBox(height: space.space1),
                        Text(
                          l10n.requestsIncomingBody,
                          style: tokens.typography.body.copyWith(
                            color: colors.textSecondary,
                          ),
                        ),
                      ],
                    ),
                  ),
                  SizedBox(width: space.space2),
                  Flexible(
                    child: UmbraStatusBadge(
                      label: l10n.requestsIncomingBadge,
                      tone: UmbraBadgeTone.accent,
                    ),
                  ),
                ],
              ),
              SizedBox(height: space.space4),
              ConsentChoiceField(
                value: _consent,
                onChanged: (choice) => setState(() => _consent = choice),
                legend: l10n.requestsConsentLegend,
                disabled: disabled,
              ),
              if (_failure != null) ...[
                SizedBox(height: space.space3),
                UmbraInlineError(
                  message: requestsFailureMessage(l10n, _failure!),
                  retryLabel: l10n.retryLabel,
                  onRetry: _deciding
                      ? () {}
                      : () => _decide(accept: _lastAccept),
                ),
              ],
              SizedBox(height: space.space4),
              Wrap(
                spacing: space.space2,
                runSpacing: space.space2,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  FilledButton(
                    onPressed: disabled ? null : () => _decide(accept: true),
                    child: _deciding
                        ? SizedBox(
                            width: tokens.sizing.iconMd,
                            height: tokens.sizing.iconMd,
                            child: const CircularProgressIndicator(
                              strokeWidth: 2,
                            ),
                          )
                        : Text(consentAcceptLabel(l10n, _consent)),
                  ),
                  TextButton(
                    onPressed: disabled ? null : () => _decide(accept: false),
                    child: Text(l10n.requestsDecline),
                  ),
                  TextButton(
                    onPressed: disabled
                        ? null
                        : () => showConsentDetailsSheet(context),
                    child: Text(l10n.requestsDetailsTrigger),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  Future<void> _decide({required bool accept}) async {
    final controller = ref.read(friendRequestsControllerProvider.notifier);
    final router = GoRouter.of(context);
    setState(() {
      _deciding = true;
      _lastAccept = accept;
      _failure = null;
    });

    final failure = accept
        ? await controller.accept(widget.item.friendship.id, _consent)
        : await controller.decline(widget.item.friendship.id);

    if (!mounted) {
      return;
    }
    if (failure == null) {
      if (accept) {
        router.go(FriendsRoutes.friends);
      } else {
        widget.onDeclined(widget.item.counterpart.displayName);
      }
      return;
    }
    setState(() {
      _deciding = false;
      _failure = failure;
    });
  }
}

class _OutgoingRequest extends StatelessWidget {
  const _OutgoingRequest({required this.item});

  final FriendshipListItem item;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final inset = space.space4;

    return Container(
      padding: EdgeInsets.all(inset),
      decoration: BoxDecoration(
        color: colors.surfaceSecondary,
        borderRadius: BorderRadius.circular(UmbraRadii.md),
      ),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  l10n.requestsOutgoing(item.counterpart.displayName),
                  style: tokens.typography.heading2.copyWith(
                    color: colors.textPrimary,
                  ),
                ),
                SizedBox(height: space.space1),
                Text(
                  l10n.requestsOutgoingBody,
                  style: tokens.typography.body.copyWith(
                    color: colors.textSecondary,
                  ),
                ),
              ],
            ),
          ),
          SizedBox(width: space.space3),
          Flexible(child: UmbraStatusBadge(label: l10n.requestsOutgoingBadge)),
        ],
      ),
    );
  }
}

class _ClosedNotice extends StatelessWidget {
  const _ClosedNotice({required this.name, required this.onBack});

  final String name;
  final VoidCallback onBack;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final inset = space.space4;

    return Container(
      padding: EdgeInsets.all(inset),
      decoration: BoxDecoration(
        color: colors.sage100,
        borderRadius: BorderRadius.circular(UmbraRadii.md),
        border: Border.all(color: colors.sage300),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(
            Icons.check_circle_outline,
            size: tokens.sizing.iconMd,
            color: colors.sage700,
          ),
          SizedBox(width: space.space3),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  l10n.requestsClosed(name),
                  style: tokens.typography.label.copyWith(
                    color: colors.sage900,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                SizedBox(height: space.space1),
                Text(
                  l10n.requestsClosedBody,
                  style: tokens.typography.caption.copyWith(
                    color: colors.sage900,
                  ),
                ),
                SizedBox(height: space.space2),
                TextButton(
                  onPressed: onBack,
                  child: Text(l10n.requestsEmptyAction),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _RequestsEmpty extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final inset = space.space5;

    return Container(
      padding: EdgeInsets.all(inset),
      decoration: BoxDecoration(
        color: colors.surfaceSecondary,
        borderRadius: BorderRadius.circular(UmbraRadii.md),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Semantics(
            header: true,
            child: Text(
              l10n.requestsEmptyTitle,
              style: tokens.typography.heading2.copyWith(
                color: colors.textPrimary,
              ),
            ),
          ),
          SizedBox(height: space.space1),
          Text(
            l10n.requestsEmptyBody,
            style: tokens.typography.body.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: space.space3),
          TextButton(
            onPressed: () => context.go(FriendsRoutes.friends),
            child: Text(l10n.requestsEmptyAction),
          ),
        ],
      ),
    );
  }
}

class _RequestsSkeleton extends StatelessWidget {
  const _RequestsSkeleton({required this.horizontal});

  final double horizontal;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final space = tokens.spacing;
    final inset = space.space5;

    return Semantics(
      label: l10n.requestsLoading,
      child: ListView(
        padding: EdgeInsets.fromLTRB(
          horizontal,
          space.space5,
          horizontal,
          space.space8,
        ),
        children: [
          UmbraSkeletonBox(height: space.space4, width: space.space8 * 4),
          SizedBox(height: space.space5),
          Container(
            padding: EdgeInsets.all(inset),
            decoration: BoxDecoration(
              color: tokens.colors.surfaceSecondary,
              borderRadius: BorderRadius.circular(UmbraRadii.lg),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                UmbraSkeletonBox(height: space.space5, width: space.space8 * 3),
                SizedBox(height: space.space2),
                UmbraSkeletonBox(height: space.space3, width: space.space8 * 4),
                SizedBox(height: space.space4),
                for (var index = 0; index < 3; index++) ...[
                  UmbraSkeletonBox(
                    height: tokens.sizing.inputHeight,
                    width: double.infinity,
                  ),
                  SizedBox(height: space.space2),
                ],
                SizedBox(height: space.space2),
                UmbraSkeletonBox(
                  height: tokens.sizing.buttonHeight,
                  width: space.space8 * 3,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _RequestsFailure extends StatelessWidget {
  const _RequestsFailure({required this.horizontal, required this.onRetry});

  final double horizontal;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final space = context.umbraSpace;
    return ListView(
      padding: EdgeInsets.fromLTRB(
        horizontal,
        space.space5,
        horizontal,
        space.space8,
      ),
      children: [
        UmbraEmptyState(
          icon: Icons.cloud_off_outlined,
          headline: l10n.requestsLoadError,
          actionLabel: l10n.retryLabel,
          onAction: onRetry,
        ),
      ],
    );
  }
}
