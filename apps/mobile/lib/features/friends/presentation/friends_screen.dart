import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_state_views.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/friends_controller.dart';
import '../data/friends_models.dart';
import '../friends_routes.dart';
import 'friends_layout.dart';
import 'widgets/friend_marks.dart';

/// Screen 9: Friends (FEAT-003).
///
/// The consent state beside each friend owns the first view: the row stays
/// quiet and the scope badge is the one saturated element. Groups sit below the
/// list as a secondary surface, and the empty state makes the invite action the
/// single next step.
class FriendsScreen extends ConsumerWidget {
  const FriendsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final data = ref.watch(friendsControllerProvider);
    final horizontal = friendsHorizontalInset(context);

    return SafeArea(
      bottom: false,
      child: Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: friendsContentWidth(context)),
          child: data.when(
            skipLoadingOnRefresh: true,
            loading: () => _FriendsSkeleton(horizontal: horizontal),
            error: (error, stack) => _FriendsFailure(
              horizontal: horizontal,
              onRetry: () => ref.invalidate(friendsControllerProvider),
            ),
            data: (value) =>
                _FriendsContent(data: value, horizontal: horizontal),
          ),
        ),
      ),
    );
  }
}

class _FriendsContent extends ConsumerWidget {
  const _FriendsContent({required this.data, required this.horizontal});

  final FriendsData data;
  final double horizontal;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final space = tokens.spacing;
    final gap = space.space4;

    return ListView(
      padding: EdgeInsets.fromLTRB(
        horizontal,
        space.space5,
        horizontal,
        space.space8,
      ),
      children: [
        _FriendsHeader(),
        if (data.offline) ...[
          SizedBox(height: space.space4),
          UmbraOfflineNotice(message: l10n.friendsOfflineNotice),
        ],
        SizedBox(height: space.space5),
        _RequestsLink(pendingCount: data.pendingCount),
        SizedBox(height: space.space5),
        if (data.friendsError)
          Padding(
            padding: EdgeInsets.only(bottom: gap),
            child: UmbraInlineError(
              message: l10n.friendsListError,
              retryLabel: l10n.retryLabel,
              onRetry: () =>
                  ref.read(friendsControllerProvider.notifier).retryFriends(),
            ),
          ),
        if (data.accepted.isEmpty && !data.friendsError)
          _FriendsEmpty()
        else if (data.accepted.isNotEmpty)
          _FriendList(items: data.accepted),
        SizedBox(height: space.space6),
        _GroupsSection(
          groups: data.groups,
          error: data.groupsError,
          onRetry: () =>
              ref.read(friendsControllerProvider.notifier).retryGroups(),
        ),
      ],
    );
  }
}

class _FriendsHeader extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Semantics(
          header: true,
          child: Text(
            l10n.friendsTitle,
            style: tokens.typography.display2.copyWith(
              color: colors.textPrimary,
            ),
          ),
        ),
        SizedBox(height: space.space2),
        Text(
          l10n.friendsSubtitle,
          style: tokens.typography.body.copyWith(color: colors.textSecondary),
        ),
        SizedBox(height: space.space3),
        Align(
          alignment: Alignment.centerRight,
          child: OutlinedButton(
            onPressed: () => context.go(FriendsRoutes.invite),
            child: Text(l10n.friendsInviteAction),
          ),
        ),
      ],
    );
  }
}

class _RequestsLink extends StatelessWidget {
  const _RequestsLink({required this.pendingCount});

  final int pendingCount;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final pending = pendingCount == 0
        ? l10n.friendsRequestsNone
        : l10n.friendsRequestsPending(pendingCount);

    return Semantics(
      button: true,
      container: true,
      child: InkWell(
        borderRadius: BorderRadius.circular(UmbraRadii.md),
        onTap: () => context.go(FriendsRoutes.requests),
        child: Container(
          padding: EdgeInsets.symmetric(
            horizontal: space.space4,
            vertical: space.space3,
          ),
          decoration: BoxDecoration(
            color: colors.surfaceSecondary,
            borderRadius: BorderRadius.circular(UmbraRadii.md),
          ),
          child: Row(
            children: [
              Icon(
                Icons.person_add_alt_1_outlined,
                size: tokens.sizing.iconMd,
                color: colors.dusk700,
              ),
              SizedBox(width: space.space3),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      l10n.friendsRequestsLabel,
                      style: tokens.typography.label.copyWith(
                        color: colors.textPrimary,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    SizedBox(height: space.space1),
                    Text(
                      pending,
                      style: tokens.typography.caption.copyWith(
                        color: colors.textSecondary,
                      ),
                    ),
                  ],
                ),
              ),
              SizedBox(width: space.space3),
              Text(
                l10n.friendsRequestsAction,
                style: tokens.typography.label.copyWith(color: colors.dusk700),
              ),
              SizedBox(width: space.space1),
              Icon(
                Icons.chevron_right,
                size: tokens.sizing.iconMd,
                color: colors.dusk700,
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _FriendsEmpty extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;

    return Column(
      children: [
        ConstrainedBox(
          constraints: BoxConstraints(maxWidth: space.space8 * 5),
          child: AspectRatio(
            aspectRatio: 4 / 3,
            child: Image.asset(
              'assets/empty-contact/master.png',
              fit: BoxFit.contain,
              semanticLabel: l10n.friendsEmptyIllustrationAlt,
            ),
          ),
        ),
        SizedBox(height: space.space5),
        Semantics(
          header: true,
          child: Text(
            l10n.friendsEmptyHeadline,
            textAlign: TextAlign.center,
            style: tokens.typography.heading2.copyWith(
              color: colors.textPrimary,
            ),
          ),
        ),
        SizedBox(height: space.space2),
        Text(
          l10n.friendsEmptyBody,
          textAlign: TextAlign.center,
          style: tokens.typography.body.copyWith(color: colors.textSecondary),
        ),
        SizedBox(height: space.space5),
        FilledButton(
          onPressed: () => context.go(FriendsRoutes.invite),
          child: Text(l10n.friendsInviteAction),
        ),
      ],
    );
  }
}

class _FriendList extends StatelessWidget {
  const _FriendList({required this.items});

  final List<FriendshipListItem> items;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final count = l10n.friendsConnectionCount(items.length);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Wrap(
          alignment: WrapAlignment.spaceBetween,
          crossAxisAlignment: WrapCrossAlignment.center,
          spacing: space.space3,
          runSpacing: space.space1,
          children: [
            Semantics(
              header: true,
              child: Text(
                l10n.friendsListHeading,
                style: tokens.typography.heading2.copyWith(
                  color: colors.textPrimary,
                ),
              ),
            ),
            Text(
              count,
              style: tokens.typography.caption.copyWith(
                color: colors.textSecondary,
              ),
            ),
          ],
        ),
        SizedBox(height: space.space3),
        for (final item in items) ...[
          _FriendRow(item: item),
          SizedBox(height: space.space3),
        ],
      ],
    );
  }
}

class _FriendRow extends StatelessWidget {
  const _FriendRow({required this.item});

  final FriendshipListItem item;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final inset = space.space4;

    return Container(
      padding: EdgeInsets.all(inset),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(UmbraRadii.md),
        border: Border.all(color: colors.border),
      ),
      child: Row(
        children: [
          FriendAvatar(displayName: item.counterpart.displayName),
          SizedBox(width: space.space3),
          Expanded(
            child: Text(
              item.counterpart.displayName,
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: tokens.typography.body.copyWith(
                color: colors.textPrimary,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
          SizedBox(width: space.space3),
          Flexible(child: ConsentBadge(consent: item.friendship.shadowConsent)),
        ],
      ),
    );
  }
}

class _GroupsSection extends StatelessWidget {
  const _GroupsSection({
    required this.groups,
    required this.error,
    required this.onRetry,
  });

  final List<FriendGroupEntity> groups;
  final bool error;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final inset = space.space4;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Semantics(
          header: true,
          child: Text(
            l10n.friendsGroupsHeading,
            style: tokens.typography.heading2.copyWith(
              color: colors.textPrimary,
            ),
          ),
        ),
        SizedBox(height: space.space1),
        Text(
          l10n.friendsGroupsHint,
          style: tokens.typography.caption.copyWith(
            color: colors.textSecondary,
          ),
        ),
        SizedBox(height: space.space3),
        if (error)
          UmbraInlineError(
            message: l10n.friendsGroupsError,
            retryLabel: l10n.retryLabel,
            onRetry: onRetry,
          )
        else if (groups.isEmpty)
          Text(
            l10n.friendsGroupsEmpty,
            style: tokens.typography.body.copyWith(color: colors.textSecondary),
          )
        else
          Container(
            padding: EdgeInsets.all(inset),
            decoration: BoxDecoration(
              color: colors.surfaceSecondary,
              borderRadius: BorderRadius.circular(UmbraRadii.md),
            ),
            child: Wrap(
              spacing: space.space2,
              runSpacing: space.space2,
              children: [
                for (final group in groups)
                  UmbraStatusBadge(
                    label: group.name,
                    tone: UmbraBadgeTone.accent,
                  ),
              ],
            ),
          ),
      ],
    );
  }
}

class _FriendsSkeleton extends StatelessWidget {
  const _FriendsSkeleton({required this.horizontal});

  final double horizontal;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final space = tokens.spacing;
    final inset = space.space4;
    final gap = space.space3;

    return Semantics(
      label: l10n.friendsLoading,
      child: ListView(
        padding: EdgeInsets.fromLTRB(
          horizontal,
          space.space5,
          horizontal,
          space.space8,
        ),
        children: [
          UmbraSkeletonBox(height: space.space6, width: space.space8 * 4),
          SizedBox(height: space.space2),
          UmbraSkeletonBox(height: space.space3, width: space.space8 * 5),
          SizedBox(height: space.space4),
          UmbraSkeletonBox(
            height: tokens.sizing.buttonHeight,
            width: space.space8 * 3,
          ),
          SizedBox(height: space.space5),
          ...List.generate(3, (_) {
            return Padding(
              padding: EdgeInsets.only(bottom: gap),
              child: Container(
                padding: EdgeInsets.all(inset),
                decoration: BoxDecoration(
                  color: tokens.colors.surfaceSecondary,
                  borderRadius: BorderRadius.circular(UmbraRadii.md),
                ),
                child: Row(
                  children: [
                    UmbraSkeletonBox(
                      height: tokens.sizing.inputHeight,
                      width: tokens.sizing.inputHeight,
                      radius: UmbraRadii.full,
                    ),
                    SizedBox(width: space.space3),
                    Expanded(child: UmbraSkeletonBox(height: space.space4)),
                    SizedBox(width: space.space3),
                    UmbraSkeletonBox(height: space.space5, width: space.space8),
                  ],
                ),
              ),
            );
          }),
        ],
      ),
    );
  }
}

class _FriendsFailure extends StatelessWidget {
  const _FriendsFailure({required this.horizontal, required this.onRetry});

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
          headline: l10n.friendsGenericError,
          actionLabel: l10n.retryLabel,
          onAction: onRetry,
        ),
      ],
    );
  }
}
