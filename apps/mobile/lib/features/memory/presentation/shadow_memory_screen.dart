import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_route.dart';
import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/memory_controller.dart';
import '../data/memory_format.dart';
import '../data/memory_models.dart';
import '../data/memory_providers.dart';
import 'widgets/memory_editor_sheet.dart';
import 'widgets/memory_row.dart';

/// Screen 17: read, correct, add, and delete what the shadow remembers.
///
/// The memory statement and its source own each row; grouping, overlays, and
/// the add action stay quiet around them (FEAT-002, C-001).
class ShadowMemoryScreen extends ConsumerStatefulWidget {
  const ShadowMemoryScreen({super.key});

  @override
  ConsumerState<ShadowMemoryScreen> createState() => _ShadowMemoryScreenState();
}

class _ShadowMemoryScreenState extends ConsumerState<ShadowMemoryScreen> {
  MemoryEditorResult? _notice;

  Future<void> _openEditor({ShadowMemory? memory}) async {
    setState(() => _notice = null);
    final result = await MemoryEditorSheet.show(context, memory: memory);
    if (!mounted || result == null) {
      return;
    }
    setState(() => _notice = result);
  }

  void _openSource(String threadId) {
    context.push('${AppRoute.conversations.path}/$threadId');
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final locale = ref.watch(memoryLocaleProvider);
    final timeZone = ref.watch(memoryTimeZoneProvider);
    final async = ref.watch(memoryControllerProvider);
    final offline = async.asData?.value.offline ?? false;

    return UmbraScaffold(
      appBar: UmbraAppBar(
        title: l10n.memoryTitle,
        backTooltip: l10n.backLabel,
        actions: [
          IconButton(
            tooltip: l10n.memoryAdd,
            icon: const Icon(Icons.add),
            onPressed: offline ? null : () => _openEditor(),
          ),
        ],
      ),
      body: async.when(
        loading: () => const _MemorySkeleton(),
        error: (error, stack) => _MemoryFrame(
          child: UmbraErrorState(
            headline: l10n.memoryLoadError,
            body: l10n.memoryIntro,
            retryLabel: l10n.retryLabel,
            onRetry: () => ref.read(memoryControllerProvider.notifier).retry(),
          ),
        ),
        data: (data) => _MemoryFrame(
          child: _MemoryList(
            memories: data.memories,
            failed: data.failed,
            offline: data.offline,
            locale: locale,
            timeZone: timeZone,
            notice: _notice,
            onAdd: () => _openEditor(),
            onOpen: (memory) => _openEditor(memory: memory),
            onOpenSource: (threadId) => _openSource(threadId),
            onRetry: () => ref.read(memoryControllerProvider.notifier).retry(),
          ),
        ),
      ),
    );
  }
}

class _MemoryFrame extends StatelessWidget {
  const _MemoryFrame({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    final spacing = context.umbraSpace;
    return SingleChildScrollView(
      padding: EdgeInsets.symmetric(
        horizontal: spacing.space4,
        vertical: spacing.space4,
      ),
      child: Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: spacing.space8 * 10),
          child: child,
        ),
      ),
    );
  }
}

class _MemoryList extends StatelessWidget {
  const _MemoryList({
    required this.memories,
    required this.failed,
    required this.offline,
    required this.locale,
    required this.timeZone,
    required this.notice,
    required this.onAdd,
    required this.onOpen,
    required this.onOpenSource,
    required this.onRetry,
  });

  final List<ShadowMemory> memories;
  final bool failed;
  final bool offline;
  final String locale;
  final String timeZone;
  final MemoryEditorResult? notice;
  final VoidCallback onAdd;
  final ValueChanged<ShadowMemory> onOpen;
  final ValueChanged<String> onOpenSource;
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
        Text(
          l10n.memoryIntro,
          style: type.body.copyWith(color: colors.textSecondary),
        ),
        if (notice != null) ...[
          SizedBox(height: spacing.space4),
          UmbraInlineNotice(
            message: notice == MemoryEditorResult.deleted
                ? l10n.memoryDeleted
                : l10n.memorySaved,
            tone: UmbraNoticeTone.success,
            liveRegion: true,
          ),
        ],
        if (offline) ...[
          SizedBox(height: spacing.space4),
          UmbraInlineNotice(
            message: l10n.memoryOfflineBody,
            tone: UmbraNoticeTone.warning,
            icon: Icons.cloud_off_outlined,
          ),
        ],
        if (failed) ...[
          SizedBox(height: spacing.space4),
          UmbraErrorState(
            headline: l10n.memoryLoadError,
            body: l10n.memoryIntro,
            retryLabel: l10n.retryLabel,
            onRetry: onRetry,
          ),
        ],
        if (memories.isEmpty) ...[
          if (!failed) ...[
            SizedBox(height: spacing.space5),
            UmbraEmptyState(
              icon: Icons.psychology_alt_outlined,
              headline: l10n.memoryEmptyTitle,
              body: l10n.memoryEmptyBody,
              actionLabel: l10n.memoryEmptyAction,
              onAction: offline ? null : onAdd,
            ),
          ],
        ] else ...[
          SizedBox(height: spacing.space4),
          for (final memory in memories)
            MemoryRow(
              memory: memory,
              kindLabel: memoryKindLabel(l10n, memory.kind),
              statusLabel: memoryStatusLabel(l10n, memory.status),
              updatedLabel: l10n.memoryUpdated(
                formatMemoryUpdated(memory.updatedAt, locale, timeZone),
              ),
              onOpen: offline ? null : () => onOpen(memory),
              onOpenSource: memory.sourceThreadId == null
                  ? null
                  : () => onOpenSource(memory.sourceThreadId!),
            ),
        ],
      ],
    );
  }
}

class _MemorySkeleton extends StatelessWidget {
  const _MemorySkeleton();

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;

    return Semantics(
      container: true,
      label: l10n.memoryLoading,
      child: ExcludeSemantics(
        child: SingleChildScrollView(
          padding: EdgeInsets.symmetric(
            horizontal: spacing.space4,
            vertical: spacing.space4,
          ),
          child: Center(
            child: ConstrainedBox(
              constraints: BoxConstraints(maxWidth: spacing.space8 * 10),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  for (var index = 0; index < 4; index++) ...[
                    Row(
                      children: [
                        UmbraSkeleton(
                          width: spacing.space8,
                          height: sizing.buttonHeight / 2,
                          borderRadius: UmbraRadii.full,
                        ),
                        const Spacer(),
                        UmbraSkeleton(
                          width: spacing.space5,
                          height: sizing.iconSm,
                          borderRadius: UmbraRadii.sm,
                        ),
                      ],
                    ),
                    SizedBox(height: spacing.space3),
                    UmbraSkeleton(height: spacing.space3),
                    SizedBox(height: spacing.space2),
                    FractionallySizedBox(
                      widthFactor: 0.7,
                      alignment: Alignment.centerLeft,
                      child: UmbraSkeleton(height: spacing.space2),
                    ),
                    SizedBox(height: spacing.space4),
                  ],
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
