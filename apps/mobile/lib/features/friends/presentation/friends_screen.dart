import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../../../core/session/session_providers.dart';
import '../controllers/friend_groups_controller.dart';
import '../controllers/friends_controller.dart';
import '../data/friends_format.dart';
import '../data/friends_models.dart';
import '../friends_routes.dart';
import 'widgets/friend_block_dialog.dart';
import 'widgets/friend_consent_sheet.dart';
import 'widgets/friend_remove_dialog.dart';
import 'widgets/friend_voice_sheet.dart';
import 'widgets/friend_rows.dart';
import 'widgets/group_name_sheet.dart';
import 'widgets/screen_lead.dart';

/// Screen 9: accepted friends, their shadow consent, and the groups policy uses.
///
/// The consent badge beside each friend is the screen's visual focus
/// (`docs/Umbra/screens/09-friends.md`); the name, avatar, groups, and request
/// link stay quieter. Loading, empty, error, and offline all compose around the
/// same layout.
class FriendsScreen extends ConsumerStatefulWidget {
  const FriendsScreen({super.key});

  @override
  ConsumerState<FriendsScreen> createState() => _FriendsScreenState();
}

class _FriendsScreenState extends ConsumerState<FriendsScreen> {
  _FriendNotice? _notice;
  String? _busyUserId;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final state = ref.watch(friendsControllerProvider);
    final currentUserId = ref.watch(sessionStateProvider).value?.user?.id ?? '';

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
        notice: _notice,
        busyUserId: _busyUserId,
        currentUserId: currentUserId,
        onDismissNotice: () => setState(() => _notice = null),
        onBlock: _block,
        onUnblock: _unblock,
        onCreateGroup: _createGroup,
        onManageGroups: () => context.push(FriendsRoutes.groups),
        onChangeConsent: _changeConsent,
        onVoice: _changeVoice,
        onRemove: _remove,
        onRetryAll: () => ref.invalidate(friendsControllerProvider),
        onRetryFriends: () =>
            ref.read(friendsControllerProvider.notifier).retryFriends(),
        onRetryGroups: () =>
            ref.read(friendsControllerProvider.notifier).retryGroups(),
      ),
    );
  }

  Future<void> _block(FriendshipListItem item) async {
    final l10n = AppLocalizations.of(context);
    final saved = await FriendBlockDialog.show(
      context,
      name: item.counterpart.displayName,
      userId: item.counterpart.id,
    );
    if (!mounted || saved != true) {
      return;
    }
    setState(
      () => _notice = _FriendNotice(
        message: l10n.friendsBlockSaved(item.counterpart.displayName),
        tone: UmbraNoticeTone.success,
      ),
    );
  }

  /// Starts a group from the Friends section and opens its editor, which is
  /// where members are added (Screens 9 and 26, Flow 10).
  Future<void> _createGroup(FriendsData data) async {
    final created = await GroupNameSheet.show(
      context,
      existingNames: [for (final group in data.groups) group.name],
      onCreate: (name) =>
          ref.read(friendGroupsControllerProvider.notifier).create(name),
    );
    if (created == null || !mounted) {
      return;
    }
    context.push(FriendsRoutes.group(created.id));
  }

  Future<void> _changeConsent(FriendshipListItem item) async {
    final l10n = AppLocalizations.of(context);
    final result = await FriendConsentSheet.show(context, item: item);
    if (!mounted || result == null) {
      return;
    }
    final name = item.counterpart.displayName;
    setState(() {
      _notice = result.status == FriendsWriteStatus.queued
          ? _FriendNotice(
              message: l10n.friendsConsentQueued,
              tone: UmbraNoticeTone.warning,
            )
          : _FriendNotice(
              message: l10n.friendsConsentSaved(name),
              tone: UmbraNoticeTone.success,
            );
    });
  }

  /// Opens the Friend voice sheet and reports the saved or removed override
  /// (Screen 9 Friend voice, FEAT-013).
  Future<void> _changeVoice(FriendshipListItem item) async {
    final l10n = AppLocalizations.of(context);
    final data = ref.read(friendsControllerProvider).value;
    final outcome = await FriendVoiceSheet.show(
      context,
      item: item,
      initialOverride: data?.voices[item.friendship.id],
    );
    if (!mounted || outcome == null) {
      return;
    }
    final name = item.counterpart.displayName;
    setState(() {
      if (outcome.removed) {
        _notice = _FriendNotice(
          message: l10n.friendsVoiceDefaultSaved(name),
          tone: UmbraNoticeTone.success,
        );
        return;
      }
      _notice = _FriendNotice(
        message: l10n.friendsVoiceSaved(name),
        tone: UmbraNoticeTone.success,
      );
    });
  }

  Future<void> _remove(FriendshipListItem item) async {
    final l10n = AppLocalizations.of(context);
    final removed = await FriendRemoveDialog.show(
      context,
      name: item.counterpart.displayName,
      friendshipId: item.friendship.id,
    );
    if (!mounted || removed != true) {
      return;
    }
    setState(
      () => _notice = _FriendNotice(
        message: l10n.friendsRemoved(item.counterpart.displayName),
        tone: UmbraNoticeTone.success,
      ),
    );
  }

  Future<void> _unblock(FriendshipListItem item, BlockEntity block) async {
    final l10n = AppLocalizations.of(context);
    setState(() => _busyUserId = item.counterpart.id);
    final result = await ref
        .read(friendsControllerProvider.notifier)
        .unblockFriend(blockId: block.id);
    if (!mounted) {
      return;
    }
    setState(() {
      _busyUserId = null;
      _notice = result.status == FriendsWriteStatus.success
          ? _FriendNotice(
              message: l10n.friendsUnblockSaved(item.counterpart.displayName),
              tone: UmbraNoticeTone.success,
            )
          : _FriendNotice(
              message: l10n.friendsUnblockError,
              tone: UmbraNoticeTone.danger,
            );
    });
  }
}

class _FriendNotice {
  const _FriendNotice({required this.message, required this.tone});

  final String message;
  final UmbraNoticeTone tone;
}

void _go(BuildContext context, String location) {
  GoRouter.maybeOf(context)?.go(location);
}

class _FriendsBody extends StatelessWidget {
  const _FriendsBody({
    required this.state,
    required this.notice,
    required this.busyUserId,
    required this.currentUserId,
    required this.onDismissNotice,
    required this.onBlock,
    required this.onUnblock,
    required this.onCreateGroup,
    required this.onManageGroups,
    required this.onChangeConsent,
    required this.onVoice,
    required this.onRemove,
    required this.onRetryAll,
    required this.onRetryFriends,
    required this.onRetryGroups,
  });

  final AsyncValue<FriendsData> state;
  final _FriendNotice? notice;
  final String? busyUserId;
  final String currentUserId;
  final VoidCallback onDismissNotice;
  final ValueChanged<FriendshipListItem> onBlock;
  final void Function(FriendshipListItem item, BlockEntity block) onUnblock;
  final ValueChanged<FriendsData> onCreateGroup;
  final VoidCallback onManageGroups;
  final ValueChanged<FriendshipListItem> onChangeConsent;
  final ValueChanged<FriendshipListItem> onVoice;
  final ValueChanged<FriendshipListItem> onRemove;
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
      notice: notice,
      busyUserId: busyUserId,
      currentUserId: currentUserId,
      onDismissNotice: onDismissNotice,
      onBlock: onBlock,
      onUnblock: onUnblock,
      onCreateGroup: onCreateGroup,
      onManageGroups: onManageGroups,
      onChangeConsent: onChangeConsent,
      onVoice: onVoice,
      onRemove: onRemove,
      onRetryFriends: onRetryFriends,
      onRetryGroups: onRetryGroups,
    );
  }
}

class _FriendsContent extends StatelessWidget {
  const _FriendsContent({
    required this.data,
    required this.notice,
    required this.busyUserId,
    required this.currentUserId,
    required this.onDismissNotice,
    required this.onBlock,
    required this.onUnblock,
    required this.onCreateGroup,
    required this.onManageGroups,
    required this.onChangeConsent,
    required this.onVoice,
    required this.onRemove,
    required this.onRetryFriends,
    required this.onRetryGroups,
  });

  final FriendsData data;
  final _FriendNotice? notice;
  final String? busyUserId;
  final String currentUserId;
  final VoidCallback onDismissNotice;
  final ValueChanged<FriendshipListItem> onBlock;
  final void Function(FriendshipListItem item, BlockEntity block) onUnblock;
  final ValueChanged<FriendsData> onCreateGroup;
  final VoidCallback onManageGroups;
  final ValueChanged<FriendshipListItem> onChangeConsent;
  final ValueChanged<FriendshipListItem> onVoice;
  final ValueChanged<FriendshipListItem> onRemove;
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

    final offlineNotice = data.offline
        ? UmbraInlineNotice(
            message: l10n.friendsOfflineNotice,
            tone: UmbraNoticeTone.info,
            liveRegion: true,
          )
        : null;
    final actionNotice = notice == null
        ? null
        : UmbraInlineNotice(
            message: notice!.message,
            tone: notice!.tone,
            liveRegion: true,
            actionLabel: l10n.threadActionDismiss,
            onAction: onDismissNotice,
          );
    final list = _FriendsListSection(
      data: data,
      busyUserId: busyUserId,
      currentUserId: currentUserId,
      onBlock: onBlock,
      onUnblock: onUnblock,
      onChangeConsent: onChangeConsent,
      onVoice: onVoice,
      onRemove: onRemove,
      onRetry: onRetryFriends,
    );
    final groups = _GroupsSection(
      data: data,
      onRetry: onRetryGroups,
      onCreate: () => onCreateGroup(data),
      onManage: onManageGroups,
    );
    final requests = RequestsLink(
      pendingCount: data.pendingCount,
      onTap: () => _go(context, FriendsRoutes.requests),
    );

    if (wide) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (offlineNotice != null || actionNotice != null)
            Padding(
              padding: EdgeInsets.fromLTRB(
                spacing.space6,
                spacing.space4,
                spacing.space6,
                0,
              ),
              child: Column(
                children: [
                  ?offlineNotice,
                  if (offlineNotice != null && actionNotice != null)
                    SizedBox(height: spacing.space3),
                  ?actionNotice,
                ],
              ),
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

    // The phone classes keep the whole page in one first view: the lead, the
    // requests link, the empty state, and the Groups block below (Screen 9).
    return ListView(
      padding: EdgeInsets.fromLTRB(
        spacing.space5,
        spacing.space4,
        spacing.space5,
        spacing.space5,
      ),
      children: [
        if (offlineNotice != null) ...[
          offlineNotice,
          SizedBox(height: spacing.space4),
        ],
        if (actionNotice != null) ...[
          actionNotice,
          SizedBox(height: spacing.space4),
        ],
        ScreenLead(text: l10n.friendsSubtitle),
        SizedBox(height: spacing.space4),
        requests,
        SizedBox(height: spacing.space4),
        list,
        SizedBox(height: spacing.space4),
        groups,
      ],
    );
  }
}

class _FriendsListSection extends StatelessWidget {
  const _FriendsListSection({
    required this.data,
    required this.busyUserId,
    required this.currentUserId,
    required this.onBlock,
    required this.onUnblock,
    required this.onChangeConsent,
    required this.onVoice,
    required this.onRemove,
    required this.onRetry,
  });

  final FriendsData data;
  final String? busyUserId;
  final String currentUserId;
  final ValueChanged<FriendshipListItem> onBlock;
  final void Function(FriendshipListItem item, BlockEntity block) onUnblock;
  final ValueChanged<FriendshipListItem> onChangeConsent;
  final ValueChanged<FriendshipListItem> onVoice;
  final ValueChanged<FriendshipListItem> onRemove;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    final contacts = data.contacts;
    if (!data.friendsError && contacts.isEmpty) {
      return _EmptyFriends(onInvite: () => _go(context, FriendsRoutes.invite));
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        UmbraSectionHeader(
          title: l10n.friendsListHeading,
          subtitle: l10n.friendsConnectionCount(contacts.length),
        ),
        SizedBox(height: spacing.space3),
        if (data.friendsError) ...[
          UmbraErrorState(
            headline: l10n.friendsListHeading,
            body: l10n.friendsListError,
            retryLabel: l10n.retryLabel,
            onRetry: onRetry,
          ),
          if (contacts.isNotEmpty) SizedBox(height: spacing.space3),
        ],
        for (var index = 0; index < contacts.length; index++)
          Builder(
            builder: (context) {
              final item = contacts[index];
              final block = data.blockFor(item.counterpart.id);
              final blockedAt = block == null
                  ? null
                  : l10n.friendsBlockedOn(
                      formatFriendDate(context, block.createdAt),
                    );
              return FriendRow(
                item: item,
                currentUserId: currentUserId,
                block: block,
                unavailable: data.contactUnavailable(item),
                voice: data.voices[item.friendship.id],
                blockedAtLabel: blockedAt,
                busy: busyUserId == item.counterpart.id,
                onBlock: () => onBlock(item),
                onUnblock: block == null ? null : () => onUnblock(item, block),
                onChangeConsent: () => onChangeConsent(item),
                onVoice: () => onVoice(item),
                onRemove: () => onRemove(item),
                showDivider: index < contacts.length - 1,
              );
            },
          ),
      ],
    );
  }
}

class _GroupsSection extends StatelessWidget {
  const _GroupsSection({
    required this.data,
    required this.onRetry,
    required this.onCreate,
    required this.onManage,
  });

  final FriendsData data;
  final VoidCallback onRetry;
  final VoidCallback onCreate;
  final VoidCallback onManage;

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
          actionLabel: l10n.friendGroupsManage,
          onAction: onManage,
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
        if (data.groups.isEmpty && !data.groupsError) ...[
          Text(
            l10n.friendsGroupsEmpty,
            style: type.body.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: spacing.space3),
        ] else
          for (var index = 0; index < data.groups.length; index++)
            FriendGroupRow(
              name: data.groups[index].name,
              memberCount: data.memberCountFor(data.groups[index].id),
              onTap: onManage,
              showDivider: index < data.groups.length - 1,
            ),
        UmbraButton(
          label: l10n.friendGroupsCreate,
          icon: Icons.group_add_outlined,
          variant: UmbraButtonVariant.secondary,
          onPressed: data.offline ? null : onCreate,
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
      compact: true,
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
