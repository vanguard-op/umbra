import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/friends_controller.dart';
import '../friends_routes.dart';
import 'widgets/friend_rows.dart';
import 'widgets/screen_lead.dart';

/// Screen 9: accepted friends, their shadow consent, and the groups policy uses.
///
/// The consent badge beside each friend is the screen's visual focus
/// (`docs/Umbra/screens/09-friends.md`); the name, avatar, groups, and request
/// link stay quieter. Loading, empty, error, and offline all compose around the
/// same layout.
class FriendsScreen extends ConsumerWidget {
  const FriendsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final state = ref.watch(friendsControllerProvider);

    return UmbraScaffold(
      appBar: UmbraAppBar(
        title: l10n.friendsTitle,
        showBack: false,
        actions: [
          IconButton(
            tooltip: l10n.friendsInviteAction,
            icon: const Icon(Icons.person_add_alt_1_outlined),
            onPressed: () => _go(context, FriendsRoutes.invite),
          ),
        ],
      ),
      body: _FriendsBody(
        state: state,
        onRetryAll: () => ref.invalidate(friendsControllerProvider),
        onRetryFriends: () =>
            ref.read(friendsControllerProvider.notifier).retryFriends(),
        onRetryGroups: () =>
            ref.read(friendsControllerProvider.notifier).retryGroups(),
      ),
    );
  }
}

void _go(BuildContext context, String location) {
  GoRouter.maybeOf(context)?.go(location);
}

class _FriendsBody extends StatelessWidget {
  const _FriendsBody({
    required this.state,
    required this.onRetryAll,
    required this.onRetryFriends,
    required this.onRetryGroups,
  });

  final AsyncValue<FriendsData> state;
  final VoidCallback onRetryAll;
  final VoidCallback onRetryFriends;
  final VoidCallback onRetryGroups;

  @override
  Widget build(BuildContext context) {
    final data = state.value;
    if (data == null) {
      if (state.hasError) {
        return _FriendsError(onRetry: onRetryAll);
      }
      return const _FriendsLoading();
    }

    return _FriendsContent(
      data: data,
      onRetryFriends: onRetryFriends,
      onRetryGroups: onRetryGroups,
    );
  }
}

class _FriendsContent extends StatelessWidget {
  const _FriendsContent({
    required this.data,
    required this.onRetryFriends,
    required this.onRetryGroups,
  });

  final FriendsData data;
  final VoidCallback onRetryFriends;
  final VoidCallback onRetryGroups;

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

    final notice = data.offline
        ? UmbraInlineNotice(
            message: l10n.friendsOfflineNotice,
            tone: UmbraNoticeTone.info,
            liveRegion: true,
          )
        : null;
    final list = _FriendsListSection(data: data, onRetry: onRetryFriends);
    final groups = _GroupsSection(data: data, onRetry: onRetryGroups);
    final requests = RequestsLink(
      pendingCount: data.pendingCount,
      onTap: () => _go(context, FriendsRoutes.requests),
    );

    if (wide) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (notice != null)
            Padding(
              padding: EdgeInsets.fromLTRB(
                spacing.space6,
                spacing.space4,
                spacing.space6,
                0,
              ),
              child: notice,
            ),
          Expanded(
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  flex: 3,
                  child: ListView(
                    padding: EdgeInsets.fromLTRB(
                      spacing.space6,
                      spacing.space4,
                      spacing.space5,
                      spacing.space6,
                    ),
                    children: [
                      ScreenLead(text: l10n.friendsSubtitle),
                      SizedBox(height: spacing.space5),
                      list,
                    ],
                  ),
                ),
                Expanded(
                  flex: 2,
                  child: ListView(
                    padding: EdgeInsets.fromLTRB(
                      0,
                      spacing.space4,
                      spacing.space6,
                      spacing.space6,
                    ),
                    children: [
                      requests,
                      SizedBox(height: spacing.space5),
                      groups,
                    ],
                  ),
                ),
              ],
            ),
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
        if (notice != null) ...[notice, SizedBox(height: spacing.space4)],
        ScreenLead(text: l10n.friendsSubtitle),
        SizedBox(height: spacing.space5),
        requests,
        SizedBox(height: spacing.space5),
        list,
        SizedBox(height: spacing.space6),
        groups,
      ],
    );
  }
}

class _FriendsListSection extends StatelessWidget {
  const _FriendsListSection({required this.data, required this.onRetry});

  final FriendsData data;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    if (!data.friendsError && data.accepted.isEmpty) {
      return _EmptyFriends(onInvite: () => _go(context, FriendsRoutes.invite));
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        UmbraSectionHeader(
          title: l10n.friendsListHeading,
          subtitle: l10n.friendsConnectionCount(data.accepted.length),
        ),
        SizedBox(height: spacing.space3),
        if (data.friendsError) ...[
          UmbraErrorState(
            headline: l10n.friendsListHeading,
            body: l10n.friendsListError,
            retryLabel: l10n.retryLabel,
            onRetry: onRetry,
          ),
          if (data.accepted.isNotEmpty) SizedBox(height: spacing.space3),
        ],
        for (var index = 0; index < data.accepted.length; index++)
          FriendRow(
            item: data.accepted[index],
            showDivider: index < data.accepted.length - 1,
          ),
      ],
    );
  }
}

class _GroupsSection extends StatelessWidget {
  const _GroupsSection({required this.data, required this.onRetry});

  final FriendsData data;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        UmbraSectionHeader(
          title: l10n.friendsGroupsHeading,
          subtitle: l10n.friendsGroupsHint,
        ),
        SizedBox(height: spacing.space3),
        if (data.groupsError) ...[
          UmbraErrorState(
            headline: l10n.friendsGroupsHeading,
            body: l10n.friendsGroupsError,
            retryLabel: l10n.retryLabel,
            onRetry: onRetry,
          ),
          if (data.groups.isNotEmpty) SizedBox(height: spacing.space3),
        ],
        if (data.groups.isNotEmpty)
          for (final group in data.groups) FriendGroupRow(name: group.name)
        else if (!data.groupsError)
          Text(
            l10n.friendsGroupsEmpty,
            style: type.body.copyWith(color: colors.textSecondary),
          ),
      ],
    );
  }
}

class _EmptyFriends extends StatelessWidget {
  const _EmptyFriends({required this.onInvite});

  final VoidCallback onInvite;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);

    return UmbraEmptyState(
      icon: Icons.person_add_alt_1_outlined,
      illustration: const EmptyFriendIllustration(),
      headline: l10n.friendsEmptyHeadline,
      body: l10n.friendsEmptyBody,
      actionLabel: l10n.friendsInviteAction,
      onAction: onInvite,
    );
  }
}

class _FriendsLoading extends StatelessWidget {
  const _FriendsLoading();

  @override
  Widget build(BuildContext context) {
    final spacing = context.umbraSpace;

    return ListView(
      padding: EdgeInsets.all(spacing.space5),
      children: const [FriendsSkeleton()],
    );
  }
}

class _FriendsError extends StatelessWidget {
  const _FriendsError({required this.onRetry});

  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    return Padding(
      padding: EdgeInsets.all(spacing.space5),
      child: UmbraErrorState(
        headline: l10n.friendsTitle,
        body: l10n.friendsGenericError,
        retryLabel: l10n.retryLabel,
        onRetry: onRetry,
      ),
    );
  }
}
