import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../../settings/settings_routes.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/thread_controller.dart';
import '../data/thread_models.dart';
import '../data/thread_providers.dart';
import '../data/thread_selection.dart';
import 'thread_format.dart';
import 'thread_layout.dart';
import 'widgets/approval_sheet.dart';
import 'widgets/memory_proposal_card.dart';
import 'widgets/shadow_profile_sheet.dart';
import 'widgets/thread_app_bar.dart';
import 'widgets/thread_composer.dart';
import 'widgets/thread_disclosure.dart';
import 'widgets/thread_message_list.dart';
import 'widgets/thread_block_dialog.dart';
import 'widgets/thread_block_notice.dart';
import 'widgets/thread_notices.dart';
import 'widgets/spawned_approval_card.dart';
import 'widgets/thread_proposal_card.dart';
import 'widgets/thread_report_dialog.dart';
import 'widgets/thread_report_notice.dart';
import 'widgets/threads_action.dart';
import 'widgets/threads_sheet.dart';

/// Screen 8: the exchange between two shadows.
///
/// The latest agent message and the decision or composer that follows it own
/// the screen; disclosure, the message grouping, and the safety notices stay
/// quieter around them (FEAT-004, FEAT-009, FEAT-010, FEAT-011).
class ThreadScreen extends ConsumerStatefulWidget {
  const ThreadScreen({
    super.key,
    required this.threadId,
    this.openApproval = false,
    this.focusIntent = false,
  });

  final String threadId;

  /// Set by Home's decision card so the waiting approval opens on arrival.
  final bool openApproval;

  /// Set by Home's Your shadow card, the Conversations shadow row, and the +
  /// action so the intent composer takes focus on arrival (Flow 12).
  final bool focusIntent;

  @override
  ConsumerState<ThreadScreen> createState() => _ThreadScreenState();
}

class _ThreadScreenState extends ConsumerState<ThreadScreen> {
  bool _autoOpened = false;
  bool _crisisLinkFailed = false;
  _ActionNotice? _notice;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final currentUserId = ref.watch(sessionStateProvider).value?.user?.id ?? '';
    final thread = ref.watch(threadControllerProvider(widget.threadId));
    final data = thread.value;
    final title = data == null
        ? l10n.threadFallbackFriend
        : threadTitle(data, currentUserId, l10n);

    return UmbraScaffold(
      appBar: ThreadAppBar(
        title: title,
        backTooltip: l10n.threadBack,
        onOpenProfile: data == null
            ? null
            : () => ShadowProfileSheet.show(
                context,
                threadId: widget.threadId,
                data: data,
              ),
        actions: [
          // The Threads action belongs to the owner-shadow session and lists
          // the threads its proposals dispatched (Screen 8 App bar).
          if (data != null && data.isOwnerShadow)
            ThreadsAction(
              openCount: data.spawnedThreadProposals
                  .where((card) => card.thread?.status != 'closed')
                  .length,
              onPressed: () => _openThreads(data),
            ),
          // An owner-shadow conversation offers no report, block, consent,
          // pause, or takeover control (Screen 8 Owner shadow).
          if (data != null && data.thread.kind != 'owner_shadow')
            _ThreadMenu(
              data: data,
              currentUserId: currentUserId,
              onSelected: (action) => _onMenu(action, data),
            ),
        ],
      ),
      body: thread.when(
        loading: () => _loading(context),
        error: (error, stack) => _error(context, error),
        data: (value) {
          _maybeOpenApproval(value);
          return _content(context, value, currentUserId, l10n);
        },
      ),
    );
  }

  Widget _loading(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    return ListView(
      padding: EdgeInsets.all(threadGutter(context)),
      children: [
        Semantics(
          container: true,
          label: l10n.threadLoading,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              UmbraSkeleton(
                height: spacing.space7,
                borderRadius: UmbraRadii.md,
              ),
              SizedBox(height: spacing.space5),
              UmbraLoadingState(label: l10n.threadLoading, rows: 3),
            ],
          ),
        ),
      ],
    );
  }

  Widget _error(BuildContext context, Object error) {
    final l10n = AppLocalizations.of(context);
    final failure = error is ApiException ? error.failure : null;
    final offline = ref.read(isOnlineProvider) == false;
    final notFound = failure is NotFoundFailure;
    final offlineNoCache = failure is NetworkFailure && offline;
    final headline = notFound
        ? l10n.threadNotFoundTitle
        : offlineNoCache
        ? l10n.threadErrorOfflineTitle
        : l10n.threadErrorTitle;
    final body = notFound
        ? l10n.threadNotFoundBody
        : offlineNoCache
        ? l10n.threadErrorOfflineBody
        : l10n.threadErrorBody;
    final spacing = context.umbraSpace;
    return ListView(
      padding: EdgeInsets.all(threadGutter(context)),
      children: [
        UmbraErrorState(
          headline: headline,
          body: body,
          retryLabel: l10n.threadErrorRetry,
          onRetry: () =>
              ref.invalidate(threadControllerProvider(widget.threadId)),
        ),
        SizedBox(height: spacing.space3),
        Align(
          alignment: Alignment.centerLeft,
          child: UmbraButton(
            label: l10n.threadErrorBack,
            onPressed: () => _go(context, '/threads'),
            variant: UmbraButtonVariant.ghost,
          ),
        ),
      ],
    );
  }

  Widget _content(
    BuildContext context,
    ThreadData data,
    String currentUserId,
    AppLocalizations l10n,
  ) {
    final spacing = context.umbraSpace;
    final now = ref.watch(threadNowProvider);
    final disclosure = threadDisclosure(data, currentUserId, l10n);
    final selfHarm = selfHarmHold(data.messages);
    final composer = composerStateFor(data);
    final pendingApproval =
        !data.readOnly &&
            data.approval != null &&
            data.approval!.approval.status == 'pending'
        ? data.approval
        : null;
    // The memory card, the approval, and the safety notices arrive after the
    // latest message, inside the scrolling timeline; the composer keeps its
    // own pinned bar below it.
    final footer = <Widget>[
      if (data.isOwnerShadow) ..._orchestration(context, data, l10n, now),
      if (data.isOwnerShadow) ..._memory(data, l10n),
      ..._notices(context, data, currentUserId, l10n, now),
      if (selfHarm != null)
        ThreadCrisisNotice(
          onOpenLink: _openCrisisLink,
          linkFailed: _crisisLinkFailed,
        ),
      if (pendingApproval != null)
        ThreadApprovalPrompt(
          item: pendingApproval,
          now: now,
          onOpen: () => _openApproval(pendingApproval, now),
          onRequestFresh: _requestFresh,
        ),
    ];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Padding(
          padding: EdgeInsets.fromLTRB(
            threadGutter(context),
            spacing.space2,
            threadGutter(context),
            spacing.space1,
          ),
          child: Center(
            child: ConstrainedBox(
              constraints: BoxConstraints(
                maxWidth: threadReadingWidth(context),
              ),
              child: ThreadDisclosureBanner(
                title: disclosure.title,
                body: disclosure.body,
              ),
            ),
          ),
        ),
        Expanded(
          child: Center(
            child: ConstrainedBox(
              constraints: BoxConstraints(
                maxWidth: threadReadingWidth(context),
              ),
              child: ThreadMessageList(
                data: data,
                currentUserId: currentUserId,
                onContactSupport: _contactSupport,
                footer: footer,
              ),
            ),
          ),
        ),
        ThreadComposer(
          state: composer,
          offline: data.offline,
          intent: data.isOwnerShadow,
          autofocus: widget.focusIntent,
          onSend: _send,
        ),
      ],
    );
  }

  /// The orchestration controls an owner-shadow conversation places after the
  /// latest message: pending proposals, one quiet pointer to the Threads
  /// sheet, and approvals surfaced from dispatched threads (Screen 8;
  /// FEAT-004, Flow 12).
  ///
  /// A dispatched thread never stacks a card in the chat; the Threads action
  /// and its sheet own that list (Screen 8 Design note).
  List<Widget> _orchestration(
    BuildContext context,
    ThreadData data,
    AppLocalizations l10n,
    DateTime now,
  ) {
    final spawned = data.spawnedThreadProposals;
    return [
      for (final card in data.proposedThreadProposals)
        ThreadProposalCard(
          threadId: widget.threadId,
          card: card,
          onCancelled: () => setState(
            () => _notice = _ActionNotice(
              message: l10n.threadProposalNothingSent,
              tone: UmbraNoticeTone.neutral,
            ),
          ),
        ),
      if (spawned.isNotEmpty)
        UmbraInlineNotice(
          message: spawned.length == 1
              ? l10n.threadSpawnedQuietOne(spawned.first.recipient.displayName)
              : l10n.threadSpawnedQuietMany(spawned.length),
          tone: UmbraNoticeTone.neutral,
          icon: Icons.forum_outlined,
          actionLabel: l10n.threadsTitle,
          onAction: () => _openThreads(data),
          liveRegion: true,
        ),
      for (final item in data.spawnedApprovals)
        ThreadSpawnedApprovalCard(
          item: item,
          now: now,
          onOpen: () => _openThread(item.action.threadId, openApproval: true),
        ),
    ];
  }

  /// Opens the Threads sheet and pushes the thread the owner chose, then
  /// re-reads the session so a reply or approval from that thread lands on
  /// return (Screen 8 Threads Bottom sheet; Flow 12).
  Future<void> _openThreads(ThreadData data) async {
    final selected = await ThreadsSheet.show(
      context,
      threads: data.spawnedThreadProposals,
      now: ref.read(threadNowProvider),
    );
    if (!mounted || selected == null) {
      return;
    }
    await _openThread(selected);
  }

  Future<void> _openThread(String threadId, {bool openApproval = false}) async {
    if (threadId.isEmpty) {
      return;
    }
    final router = GoRouter.maybeOf(context);
    if (router == null) {
      return;
    }
    final query = openApproval ? '?approval=1' : '';
    await router.push('/threads/$threadId$query');
    if (!mounted) {
      return;
    }
    // The thread may have carried a reply or an approval decision, so the
    // owner's session re-reads its Threads list and inline approval on return
    // (Screen 8 Threads Bottom sheet, Approval card).
    ref.invalidate(threadControllerProvider(widget.threadId));
  }

  /// The memory states an owner-shadow conversation can follow the reply with
  /// (Screen 8 Memory proposal, Not saved, Limited; FEAT-002).
  ///
  /// Every branch reads the reply's own memoryOutcome through [ThreadData];
  /// the proposal's content is the only thing the memory read contributes.
  List<Widget> _memory(ThreadData data, AppLocalizations l10n) {
    final proposal = data.memoryProposal;
    final remembered = data.remembered;
    return [
      if (proposal != null)
        ThreadMemoryProposalCard(
          threadId: widget.threadId,
          proposal: proposal,
          sourceTime: memorySourceTime(proposal, data.messages),
        ),
      if (remembered != null)
        ThreadMemorySavedCard(memory: remembered, onOpenMemory: _openMemory),
      if (data.notSaved)
        UmbraInlineNotice(
          message: l10n.threadMemoryNotSaved,
          tone: UmbraNoticeTone.neutral,
          icon: Icons.info_outline,
          liveRegion: true,
        ),
      if (data.memoryLimited)
        ThreadBanner(
          title: l10n.threadMemoryLimitedTitle,
          body: l10n.threadMemoryLimited,
          tone: UmbraNoticeTone.warning,
          icon: Icons.psychology_alt_outlined,
          liveRegion: true,
        ),
    ];
  }

  void _openMemory() {
    GoRouter.maybeOf(context)?.push(SettingsRoutes.memory);
  }

  List<Widget> _notices(
    BuildContext context,
    ThreadData data,
    String currentUserId,
    AppLocalizations l10n,
    DateTime now,
  ) {
    final notices = <Widget>[];

    if (data.offline) {
      notices.add(
        ThreadBanner(
          title: l10n.threadOfflineTitle,
          body: l10n.threadOfflineBody,
          tone: UmbraNoticeTone.warning,
          icon: Icons.cloud_off_outlined,
          liveRegion: true,
        ),
      );
    }
    if (data.block != null) {
      notices.add(
        ThreadBlockNotice(
          name: threadFriendName(data, currentUserId, l10n),
          unavailable: false,
          onUnblock: () => _unblock(data, l10n),
        ),
      );
    } else if (data.contactUnavailable) {
      notices.add(
        ThreadBlockNotice(
          name: threadFriendName(data, currentUserId, l10n),
          unavailable: true,
          onUnblock: () => Future<bool>.value(false),
        ),
      );
    } else if (data.friendshipEnded) {
      // The friendship was revoked: the conversation stays readable with no
      // composer, shadow contact, approval, pause, resume, or consent control
      // (Screen 8 Ended; FEAT-003).
      notices.add(
        ThreadBanner(
          title: l10n.threadFriendshipEndedTitle,
          body: l10n.threadFriendshipEndedBody,
          tone: UmbraNoticeTone.neutral,
          icon: Icons.person_off_outlined,
          liveRegion: true,
        ),
      );
    } else if (data.consentEnded) {
      notices.add(
        ThreadBanner(
          title: l10n.threadConsentEndedTitle,
          body: l10n.threadConsentEndedBody,
          tone: UmbraNoticeTone.neutral,
          icon: Icons.lock_outline,
          liveRegion: true,
        ),
      );
    }
    if (data.thread.status == 'paused') {
      // One notice per cause: an owner pause names the owner and the time, and
      // stays separate from a safety review or a provider outage that holds
      // the same thread (Screen 8 Paused states, C-001 revision 14).
      final causes = data.thread.effectivePauseCauses;
      if (causes.contains('owner')) {
        notices.add(
          ThreadBanner(
            title: threadPausedByTitle(data, currentUserId, l10n),
            body: l10n.threadPausedByOwnerBody,
            detail: threadPausedAtLabel(data, now, l10n),
            tone: UmbraNoticeTone.warning,
            icon: Icons.pause_circle_outline,
            liveRegion: true,
          ),
        );
      }
      if (causes.contains('safety')) {
        notices.add(
          ThreadBanner(
            title: l10n.threadPausedTitle,
            body: l10n.threadPausedSafety,
            tone: UmbraNoticeTone.warning,
            icon: Icons.shield_outlined,
            liveRegion: true,
          ),
        );
      }
      if (causes.contains('provider')) {
        notices.add(
          ThreadBanner(
            title: l10n.threadPausedTitle,
            body: l10n.threadPausedProvider,
            tone: UmbraNoticeTone.warning,
            icon: Icons.cloud_off_outlined,
            liveRegion: true,
          ),
        );
      }
    }
    if (data.takenOver) {
      notices.add(
        ThreadBanner(
          title: l10n.threadTakenOverTitle,
          body: l10n.threadTakenOverBody,
          tone: UmbraNoticeTone.success,
          icon: Icons.person_outline,
          liveRegion: true,
        ),
      );
    }
    if (data.replayFailure != null) {
      notices.add(
        ThreadBanner(
          title: l10n.threadActionGeneric,
          body: failureMessage(l10n, data.replayFailure!),
          tone: UmbraNoticeTone.danger,
          icon: Icons.sync_problem_outlined,
          liveRegion: true,
        ),
      );
    }
    notices.add(
      ThreadReportNotice(
        report: data.report,
        failed: data.reportFailed,
        onRetry: () => ref
            .read(threadControllerProvider(widget.threadId).notifier)
            .retryReportStatus(),
        onOpenSettings: () => _go(context, SettingsRoutes.settings),
      ),
    );
    final decision = data.decision;
    if (decision != null) {
      final edited = decision.previousAction != null;
      final approved = decision.approval.status == 'approved';
      notices.add(
        UmbraInlineNotice(
          message: approved
              ? edited
                    ? l10n.threadApprovalEdited
                    : l10n.threadApprovalApproved
              : l10n.threadApprovalDenied,
          tone: approved ? UmbraNoticeTone.success : UmbraNoticeTone.warning,
          liveRegion: true,
        ),
      );
    } else if (data.approvalQueued) {
      notices.add(
        UmbraInlineNotice(
          message: l10n.threadApprovalQueued,
          tone: UmbraNoticeTone.info,
          icon: Icons.schedule_outlined,
          liveRegion: true,
        ),
      );
    }
    final notice = _notice;
    if (notice != null) {
      notices.add(
        UmbraInlineNotice(
          message: notice.message,
          tone: notice.tone,
          liveRegion: true,
          actionLabel: l10n.threadActionDismiss,
          onAction: () => setState(() => _notice = null),
        ),
      );
    }
    return notices;
  }

  void _maybeOpenApproval(ThreadData data) {
    final approval = data.approval;
    if (!widget.openApproval ||
        _autoOpened ||
        approval == null ||
        approval.approval.status != 'pending') {
      return;
    }
    _autoOpened = true;
    final now = ref.read(threadNowProvider);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted && data.approval != null) {
        _openApproval(approval, now);
      }
    });
  }

  Future<void> _openApproval(ThreadApprovalListItem item, DateTime now) async {
    await ApprovalSheet.show(
      context,
      threadId: widget.threadId,
      item: item,
      now: now,
    );
  }

  Future<bool> _send(String body) async {
    final l10n = AppLocalizations.of(context);
    final result = await ref
        .read(threadControllerProvider(widget.threadId).notifier)
        .sendMessage(body);
    if (!mounted) {
      return false;
    }
    if (result.failure != null) {
      setState(
        () => _notice = _ActionNotice(
          message: failureMessage(l10n, result.failure!),
          tone: UmbraNoticeTone.danger,
        ),
      );
      return false;
    }
    if (result.isQueued) {
      setState(
        () => _notice = _ActionNotice(
          message: l10n.threadQueuedTitle,
          tone: UmbraNoticeTone.info,
        ),
      );
    } else {
      setState(() => _notice = null);
    }
    return true;
  }

  Future<void> _requestFresh() async {
    final l10n = AppLocalizations.of(context);
    final result = await ref
        .read(threadControllerProvider(widget.threadId).notifier)
        .sendMessage(l10n.threadApprovalFreshMessage);
    if (!mounted) {
      return;
    }
    setState(() {
      _notice = result.failure != null
          ? _ActionNotice(
              message: failureMessage(l10n, result.failure!),
              tone: UmbraNoticeTone.danger,
            )
          : _ActionNotice(
              message: result.isQueued
                  ? l10n.threadQueuedTitle
                  : l10n.threadApprovalRequestFresh,
              tone: UmbraNoticeTone.info,
            );
    });
  }

  /// Pauses or resumes delivery and surfaces a rejected write inline, leaving
  /// the thread as it was (Screen 8 Pause thread Error, Resume thread Error).
  Future<void> _setPause({
    required bool pause,
    required AppLocalizations l10n,
  }) async {
    final controller = ref.read(
      threadControllerProvider(widget.threadId).notifier,
    );
    final result = pause
        ? await controller.pauseThread()
        : await controller.resumeThread();
    if (!mounted) {
      return;
    }
    setState(() {
      _notice = result.failure == null
          ? null
          : _ActionNotice(
              message: failureMessage(l10n, result.failure!),
              tone: UmbraNoticeTone.danger,
            );
    });
  }

  Future<void> _onMenu(_ThreadMenuAction action, ThreadData? data) async {
    if (data == null) {
      return;
    }
    final l10n = AppLocalizations.of(context);
    switch (action) {
      case _ThreadMenuAction.pause:
        await _setPause(pause: true, l10n: l10n);
        break;
      case _ThreadMenuAction.resume:
        await _setPause(pause: false, l10n: l10n);
        break;
      case _ThreadMenuAction.report:
        await ThreadReportDialog.show(context, threadId: widget.threadId);
        break;
      case _ThreadMenuAction.block:
        final block = data.block;
        if (block != null) {
          final saved = await _unblock(data, l10n);
          if (!saved && mounted) {
            setState(
              () => _notice = _ActionNotice(
                message: l10n.threadUnblockError,
                tone: UmbraNoticeTone.danger,
              ),
            );
          }
          break;
        }
        await ThreadBlockDialog.show(
          context,
          threadId: widget.threadId,
          name: threadFriendName(data, _currentUserIdValue(), l10n),
        );
        break;
      case _ThreadMenuAction.withdraw:
        final confirmed = await UmbraDialog.show(
          context,
          title: l10n.threadWithdrawTitle,
          content: Text(l10n.threadWithdrawBody),
          cancelLabel: l10n.threadWithdrawCancel,
          confirmLabel: l10n.threadWithdrawConfirm,
          destructive: true,
        );
        if (confirmed != true || !mounted) {
          return;
        }
        final result = await ref
            .read(threadControllerProvider(widget.threadId).notifier)
            .withdrawConsent();
        if (!mounted) {
          return;
        }
        if (result.failure != null) {
          setState(
            () => _notice = _ActionNotice(
              message: failureMessage(l10n, result.failure!),
              tone: UmbraNoticeTone.danger,
            ),
          );
        } else if (result.isQueued) {
          setState(
            () => _notice = _ActionNotice(
              message: l10n.threadWithdrawQueued,
              tone: UmbraNoticeTone.info,
            ),
          );
        }
        break;
      case _ThreadMenuAction.takeOver:
        final confirmed = await UmbraDialog.show(
          context,
          title: l10n.threadTakeoverTitle,
          content: Text(l10n.threadTakeoverBody),
          cancelLabel: l10n.threadTakeoverCancel,
          confirmLabel: l10n.threadTakeoverConfirm,
        );
        if (confirmed != true || !mounted) {
          return;
        }
        final result = await ref
            .read(threadControllerProvider(widget.threadId).notifier)
            .takeOver();
        if (!mounted) {
          return;
        }
        if (result.failure != null) {
          setState(
            () => _notice = _ActionNotice(
              message: failureMessage(l10n, result.failure!),
              tone: UmbraNoticeTone.danger,
            ),
          );
        }
        break;
      case _ThreadMenuAction.actionLog:
        break;
    }
  }

  /// Removes the viewer's block and reports the outcome inline (FEAT-010).
  Future<bool> _unblock(ThreadData data, AppLocalizations l10n) async {
    final result = await ref
        .read(threadControllerProvider(widget.threadId).notifier)
        .unblockPerson();
    if (!mounted) {
      return false;
    }
    if (result.failure != null) {
      return false;
    }
    final name = threadFriendName(data, _currentUserIdValue(), l10n);
    setState(
      () => _notice = _ActionNotice(
        message: l10n.threadUnblocked(name),
        tone: UmbraNoticeTone.success,
      ),
    );
    return true;
  }

  String _currentUserIdValue() =>
      ref.read(sessionStateProvider).value?.user?.id ?? '';

  Future<void> _contactSupport() async {
    final l10n = AppLocalizations.of(context);
    final opened = await launchUrl(
      Uri(scheme: 'mailto', path: l10n.supportEmail),
    );
    if (!mounted || opened) {
      return;
    }
    setState(
      () => _notice = _ActionNotice(
        message: l10n.threadSupportEmail,
        tone: UmbraNoticeTone.info,
      ),
    );
  }

  Future<void> _openCrisisLink() async {
    final opened = await launchUrl(Uri.parse('https://988lifeline.org'));
    if (!mounted) {
      return;
    }
    if (!opened) {
      setState(() => _crisisLinkFailed = true);
    }
  }
}

void _go(BuildContext context, String location) {
  GoRouter.maybeOf(context)?.go(location);
}

enum _ThreadMenuAction {
  pause,
  resume,
  report,
  block,
  withdraw,
  takeOver,
  actionLog,
}

class _ThreadMenu extends StatelessWidget {
  const _ThreadMenu({
    required this.data,
    required this.currentUserId,
    required this.onSelected,
  });

  final ThreadData? data;
  final String currentUserId;
  final ValueChanged<_ThreadMenuAction> onSelected;

  String _nameFor(BuildContext context, ThreadData data) =>
      threadFriendName(data, currentUserId, AppLocalizations.of(context));

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final current = data;
    final closed = current?.thread.status == 'closed';
    final consentEnded = current?.consentEnded ?? false;
    final ended = current?.friendshipEnded ?? false;
    final locked =
        current != null && (current.readOnly || current.contactUnavailable);
    final canWithdraw = current?.friendship != null && !consentEnded && !locked;
    final canTakeOver = current != null && !closed && !consentEnded && !locked;
    final showBlock =
        current != null &&
        !ended &&
        current.thread.kind != 'owner_shadow' &&
        !current.contactUnavailable;
    // A forbidden thread has no pause control at all, not a disabled one
    // (Screen 8: owner-shadow, blocked, unavailable, consent-ended, closed).
    final pauseAction = current == null
        ? ThreadPauseAction.none
        : threadPauseActionFor(current, currentUserId);

    // An ended friendship offers Report only: no pause, block, withdraw, or
    // takeover control survives the removal (Screen 8 Ended).
    if (ended) {
      return PopupMenuButton<_ThreadMenuAction>(
        tooltip: l10n.threadOptions,
        icon: const Icon(Icons.more_vert),
        onSelected: onSelected,
        itemBuilder: (context) => [
          PopupMenuItem(
            value: _ThreadMenuAction.report,
            enabled: current != null,
            child: Text(l10n.threadReport),
          ),
        ],
      );
    }

    return PopupMenuButton<_ThreadMenuAction>(
      tooltip: l10n.threadOptions,
      icon: const Icon(Icons.more_vert),
      onSelected: onSelected,
      itemBuilder: (context) => [
        if (pauseAction != ThreadPauseAction.none)
          PopupMenuItem(
            value: pauseAction == ThreadPauseAction.resume
                ? _ThreadMenuAction.resume
                : _ThreadMenuAction.pause,
            child: Text(
              pauseAction == ThreadPauseAction.resume
                  ? l10n.threadResume
                  : l10n.threadPause,
            ),
          ),
        PopupMenuItem(
          value: _ThreadMenuAction.report,
          enabled: current != null,
          child: Text(l10n.threadReport),
        ),
        if (showBlock)
          PopupMenuItem(
            value: _ThreadMenuAction.block,
            child: Text(
              current.block == null
                  ? l10n.threadBlockMenu(_nameFor(context, current))
                  : l10n.threadUnblockMenu(_nameFor(context, current)),
            ),
          ),
        PopupMenuItem(
          value: _ThreadMenuAction.withdraw,
          enabled: canWithdraw,
          child: Text(l10n.threadWithdraw),
        ),
        PopupMenuItem(
          value: _ThreadMenuAction.takeOver,
          enabled: canTakeOver,
          child: Text(l10n.threadTakeOver),
        ),
        PopupMenuItem(
          value: _ThreadMenuAction.actionLog,
          enabled: false,
          child: Text(l10n.threadActionLog),
        ),
      ],
    );
  }
}

class _ActionNotice {
  const _ActionNotice({required this.message, required this.tone});

  final String message;
  final UmbraNoticeTone tone;
}
