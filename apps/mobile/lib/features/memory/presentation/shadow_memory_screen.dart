import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_state_views.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/memory_controller.dart';
import '../data/memory_format.dart';
import '../data/memory_models.dart';
import '../data/memory_providers.dart';
import 'widgets/memory_delete_dialog.dart';
import 'widgets/memory_editor_sheet.dart';

/// Screen 17: Shadow Memory (FEAT-002).
///
/// The memory statement and its source own the list; kind, status, and the last
/// change stay quiet metadata. The same sheet adds and edits, and a delete
/// confirms before the shadow stops citing the memory.
class ShadowMemoryScreen extends ConsumerWidget {
  const ShadowMemoryScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final data = ref.watch(memoryControllerProvider);
    final locale = ref.watch(memoryLocaleProvider);
    final timeZone = ref.watch(memoryTimeZoneProvider);
    final device = umbraDeviceClassForWidth(MediaQuery.sizeOf(context).width);
    final horizontal = device == UmbraDeviceClass.mobile
        ? context.umbraSpace.space5
        : context.umbraSpace.space6;
    final maxWidth = switch (device) {
      UmbraDeviceClass.mobile => double.infinity,
      UmbraDeviceClass.tablet => context.umbraSpace.space8 * 12,
      UmbraDeviceClass.desktop => context.umbraSpace.space8 * 14,
    };

    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          tooltip: l10n.backLabel,
          icon: const Icon(Icons.arrow_back),
          onPressed: () => _back(context),
        ),
        title: Text(l10n.memoryTitle),
      ),
      body: SafeArea(
        bottom: false,
        child: Center(
          child: ConstrainedBox(
            constraints: BoxConstraints(maxWidth: maxWidth),
            child: data.when(
              skipLoadingOnRefresh: true,
              loading: () => _MemorySkeleton(horizontal: horizontal),
              error: (error, stack) => _MemoryFailure(
                horizontal: horizontal,
                onRetry: () =>
                    ref.read(memoryControllerProvider.notifier).retry(),
              ),
              data: (value) => _MemoryContent(
                data: value,
                locale: locale,
                timeZone: timeZone,
                horizontal: horizontal,
                onAdd: value.offline ? null : () => _openEditor(context, ref),
                onOpen: (memory) => _openEditor(context, ref, memory: memory),
                onRetry: () =>
                    ref.read(memoryControllerProvider.notifier).retry(),
              ),
            ),
          ),
        ),
      ),
    );
  }

  void _back(BuildContext context) {
    if (context.canPop()) {
      context.pop();
      return;
    }
    context.go('/settings');
  }

  Future<void> _openEditor(
    BuildContext context,
    WidgetRef ref, {
    ShadowMemory? memory,
  }) async {
    final l10n = AppLocalizations.of(context);
    final result = await showModalBottomSheet<MemorySheetResult>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      builder: (context) => MemoryEditorSheet(memory: memory),
    );
    if (!context.mounted || result == null) {
      return;
    }
    switch (result) {
      case MemorySaved():
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(l10n.memorySaved)));
      case MemoryDeleteRequested(:final memory):
        final deleted = await showDialog<bool>(
          context: context,
          builder: (context) => MemoryDeleteDialog(
            memory: memory,
            onConfirm: () async {
              final outcome = await ref
                  .read(memoryControllerProvider.notifier)
                  .delete(memory);
              return outcome.failure;
            },
          ),
        );
        if (deleted == true && context.mounted) {
          ScaffoldMessenger.of(context)
              .showSnackBar(SnackBar(content: Text(l10n.memoryDeleted)));
        }
      case MemoryOpenSource(:final threadId):
        context.go('/threads/${Uri.encodeComponent(threadId)}');
    }
  }
}

class _MemoryContent extends StatelessWidget {
  const _MemoryContent({
    required this.data,
    required this.locale,
    required this.timeZone,
    required this.horizontal,
    required this.onAdd,
    required this.onOpen,
    required this.onRetry,
  });

  final MemoryData data;
  final String locale;
  final String timeZone;
  final double horizontal;
  final VoidCallback? onAdd;
  final ValueChanged<ShadowMemory> onOpen;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final space = context.umbraSpace;
    final showEmpty = !data.failed && data.memories.isEmpty;

    return SingleChildScrollView(
      padding: EdgeInsets.fromLTRB(
        horizontal,
        space.space5,
        horizontal,
        space.space8,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _Intro(onAdd: onAdd),
          if (data.offline) ...[
            SizedBox(height: space.space4),
            UmbraOfflineNotice(
              message: '${l10n.memoryOfflineTitle}. ${l10n.memoryOfflineBody}',
            ),
          ],
          if (data.failed) ...[
            SizedBox(height: space.space4),
            UmbraInlineError(
              message: l10n.memoryLoadError,
              retryLabel: l10n.retryLabel,
              onRetry: onRetry,
            ),
          ],
          SizedBox(height: space.space5),
          if (showEmpty)
            UmbraEmptyState(
              icon: Icons.auto_stories_outlined,
              headline: l10n.memoryEmptyTitle,
              body: l10n.memoryEmptyBody,
              actionLabel: l10n.memoryEmptyAction,
              onAction: onAdd,
            )
          else
            for (final memory in data.memories) ...[
              _MemoryRow(
                key: ValueKey('memory-row-${memory.id}'),
                memory: memory,
                locale: locale,
                timeZone: timeZone,
                onTap: data.offline ? null : () => onOpen(memory),
              ),
              SizedBox(height: space.space2),
            ],
        ],
      ),
    );
  }
}

class _Intro extends StatelessWidget {
  const _Intro({required this.onAdd});

  final VoidCallback? onAdd;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;

    return Wrap(
      alignment: WrapAlignment.spaceBetween,
      crossAxisAlignment: WrapCrossAlignment.center,
      spacing: space.space4,
      runSpacing: space.space3,
      children: [
        ConstrainedBox(
          constraints: BoxConstraints(maxWidth: space.space8 * 8),
          child: Text(
            l10n.memoryIntro,
            style: tokens.typography.body.copyWith(color: colors.textSecondary),
          ),
        ),
        OutlinedButton(onPressed: onAdd, child: Text(l10n.memoryAdd)),
      ],
    );
  }
}

class _MemoryRow extends StatelessWidget {
  const _MemoryRow({
    super.key,
    required this.memory,
    required this.locale,
    required this.timeZone,
    required this.onTap,
  });

  final ShadowMemory memory;
  final String locale;
  final String timeZone;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final kind = memoryKindLabel(l10n, memory.kind);
    final status = memoryStatusLabel(l10n, memory.status);
    final source = hasMemorySource(memory);

    return Semantics(
      button: onTap != null,
      label: l10n.memoryRowOpen(kind),
      excludeSemantics: onTap != null,
      child: Material(
        color: Colors.transparent,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(UmbraRadii.md),
          side: BorderSide(color: colors.border),
        ),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: onTap,
          child: ConstrainedBox(
            constraints: BoxConstraints(minHeight: tokens.sizing.buttonHeight),
            child: Padding(
              padding: EdgeInsets.symmetric(
                horizontal: space.space4,
                vertical: space.space3,
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    memory.content,
                    style: tokens.typography.bodyLg.copyWith(
                      color: colors.textPrimary,
                    ),
                  ),
                  SizedBox(height: space.space2),
                  Wrap(
                    crossAxisAlignment: WrapCrossAlignment.center,
                    spacing: space.space2,
                    runSpacing: space.space1,
                    children: [
                      Text(
                        kind,
                        style: tokens.typography.label.copyWith(
                          color: colors.textSecondary,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                      if (status != null)
                        UmbraStatusBadge(
                          label: status,
                          tone: memory.status == 'proposed'
                              ? UmbraBadgeTone.accent
                              : UmbraBadgeTone.warning,
                        ),
                      if (source)
                        Text(
                          l10n.memorySource,
                          style: tokens.typography.caption.copyWith(
                            color: colors.textSecondary,
                          ),
                        ),
                    ],
                  ),
                  SizedBox(height: space.space1),
                  Text(
                    l10n.memoryUpdated(
                      formatMemoryUpdated(memory.updatedAt, locale, timeZone),
                    ),
                    style: tokens.typography.caption.copyWith(
                      color: colors.textSecondary,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _MemorySkeleton extends StatelessWidget {
  const _MemorySkeleton({required this.horizontal});

  final double horizontal;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final space = context.umbraSpace;
    final inset = space.space4;

    return Semantics(
      label: l10n.memoryLoading,
      child: ListView(
        padding: EdgeInsets.fromLTRB(
          horizontal,
          space.space5,
          horizontal,
          space.space8,
        ),
        children: [
          UmbraSkeletonBox(height: space.space3),
          SizedBox(height: space.space2),
          UmbraSkeletonBox(height: space.space3, width: space.space8 * 4),
          SizedBox(height: space.space5),
          for (var index = 0; index < 3; index++) ...[
            Container(
              padding: EdgeInsets.all(inset),
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(UmbraRadii.md),
                border: Border.all(color: context.umbraColors.border),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  UmbraSkeletonBox(width: space.space8, height: space.space2),
                  SizedBox(height: space.space3),
                  UmbraSkeletonBox(height: space.space3),
                  SizedBox(height: space.space2),
                  UmbraSkeletonBox(
                    height: space.space3,
                    width: space.space8 * 3,
                  ),
                ],
              ),
            ),
            SizedBox(height: space.space2),
          ],
        ],
      ),
    );
  }
}

class _MemoryFailure extends StatelessWidget {
  const _MemoryFailure({required this.horizontal, required this.onRetry});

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
          headline: l10n.memoryLoadError,
          actionLabel: l10n.retryLabel,
          onAction: onRetry,
        ),
      ],
    );
  }
}
