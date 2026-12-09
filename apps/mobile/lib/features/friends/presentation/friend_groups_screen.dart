import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../controllers/friend_groups_controller.dart';
import '../data/friends_models.dart';
import '../friends_routes.dart';
import 'widgets/friend_rows.dart';
import 'widgets/group_name_sheet.dart';
import 'widgets/group_skeletons.dart';

/// Screen 25: the owner's friend groups and their member counts (FEAT-005,
/// Flow 10).
///
/// The group rows and their member counts own the screen; the create action,
/// the empty state, and the row density stay quieter. Loading, empty, error,
/// and offline compose around the same list.
class FriendGroupsScreen extends ConsumerWidget {
  const FriendGroupsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final async = ref.watch(friendGroupsControllerProvider);
    final data = async.asData?.value;
    final offline = data?.offline ?? false;
    final canCreate = !offline && !async.isLoading;

    return UmbraScaffold(
      appBar: UmbraAppBar(
        title: l10n.friendGroupsTitle,
        backTooltip: l10n.friendGroupsBack,
        actions: [
          IconButton(
            tooltip: l10n.friendGroupsCreate,
            icon: const Icon(Icons.group_add_outlined),
            onPressed: canCreate ? () => _create(context, ref) : null,
          ),
        ],
      ),
      body: async.when(
        loading: () => _GroupsFrame(
          child: Padding(
            padding: EdgeInsets.symmetric(vertical: spacing.space4),
            child: const FriendGroupsSkeleton(),
          ),
        ),
        error: (error, stack) => _GroupsFrame(
          child: UmbraErrorState(
            headline: l10n.friendGroupsLoadError,
            body: l10n.friendGroupsLoadErrorBody,
            retryLabel: l10n.retryLabel,
            onRetry: () =>
                ref.read(friendGroupsControllerProvider.notifier).retry(),
          ),
        ),
        data: (data) => _GroupsContent(
          data: data,
          onCreate: () => _create(context, ref),
          onRetry: () =>
              ref.read(friendGroupsControllerProvider.notifier).retry(),
          onOpen: (group) => context.push(FriendsRoutes.group(group.id)),
        ),
      ),
    );
  }

  Future<void> _create(BuildContext context, WidgetRef ref) async {
    final data = ref.read(friendGroupsControllerProvider).asData?.value;
    final groups = data == null
        ? const <FriendGroupEntity>[]
        : [for (final summary in data.summaries) summary.group];
    final created = await GroupNameSheet.show(
      context,
      existingNames: [for (final group in groups) group.name],
      onCreate: (name) =>
          ref.read(friendGroupsControllerProvider.notifier).create(name),
    );
    if (created == null || !context.mounted) {
      return;
    }
    context.push(FriendsRoutes.group(created.id));
  }
}

class _GroupsFrame extends StatelessWidget {
  const _GroupsFrame({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    final spacing = context.umbraSpace;
    return SingleChildScrollView(
      padding: EdgeInsets.symmetric(
        horizontal: spacing.space5,
        vertical: spacing.space4,
      ),
      child: Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: spacing.space8 * 12),
          child: child,
        ),
      ),
    );
  }
}

class _GroupsContent extends StatelessWidget {
  const _GroupsContent({
    required this.data,
    required this.onCreate,
    required this.onRetry,
    required this.onOpen,
  });

  final FriendGroupsData data;
  final VoidCallback onCreate;
  final VoidCallback onRetry;
  final ValueChanged<FriendGroupEntity> onOpen;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final summarise = data.summaries;

    return _GroupsFrame(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (data.offline) ...[
            UmbraInlineNotice(
              message: l10n.friendGroupsOffline,
              tone: UmbraNoticeTone.warning,
              icon: Icons.cloud_off_outlined,
              liveRegion: true,
            ),
            SizedBox(height: spacing.space4),
          ],
          if (data.failed) ...[
            UmbraErrorState(
              headline: l10n.friendGroupsLoadError,
              body: l10n.friendGroupsLoadErrorBody,
              retryLabel: l10n.retryLabel,
              onRetry: onRetry,
            ),
            SizedBox(height: spacing.space4),
          ],
          if (!data.failed && summarise.isEmpty)
            UmbraEmptyState(
              compact: true,
              icon: Icons.group_add_outlined,
              headline: l10n.friendGroupsEmptyTitle,
              body: l10n.friendGroupsEmptyBody,
              actionLabel: l10n.friendGroupsEmptyAction,
              onAction: data.offline ? null : onCreate,
            )
          else ...[
            Text(
              l10n.friendGroupsIntro,
              style: type.body.copyWith(color: colors.textSecondary),
            ),
            SizedBox(height: spacing.space4),
            UmbraButton(
              label: l10n.friendGroupsCreate,
              icon: Icons.group_add_outlined,
              onPressed: data.offline ? null : onCreate,
            ),
            SizedBox(height: spacing.space4),
            for (var index = 0; index < summarise.length; index++)
              FriendGroupRow(
                name: summarise[index].group.name,
                memberCount: summarise[index].memberCount,
                onTap: () => onOpen(summarise[index].group),
                showDivider: index < summarise.length - 1,
              ),
          ],
        ],
      ),
    );
  }
}
