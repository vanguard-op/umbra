import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../../../core/widgets/umbra_state_views.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/thread_controller.dart';
import '../data/thread_models.dart';
import '../data/thread_providers.dart';
import '../data/thread_selection.dart';
import 'thread_format.dart';
import 'widgets/approval_sheet.dart';
import 'widgets/thread_dialogs.dart';
import 'widgets/thread_message_list.dart';
import 'widgets/thread_notices.dart';

/// Screen 8: Thread (docs/Umbra/screens/08-thread.md; FEAT-004, FEAT-009,
/// FEAT-010, FEAT-011).
///
/// The latest agent message and the control that follows it own the first
/// view. The disclosure banner, message list, approval sheet, composer, and
/// the report, withdraw, and takeover dialogs share the thread's live state.
class ThreadScreen extends ConsumerStatefulWidget {
  const ThreadScreen({super.key, required this.threadId});

  final String threadId;

  @override
  ConsumerState<ThreadScreen> createState() => _ThreadScreenState();
}

const _expiryTick = Duration(seconds: 30);
const _pinnedNoticeHeightFactor = 0.42;
const _supportEmail = 'support@umbra.app';
const _crisisResourceUrl = 'https://988lifeline.org';

class _ThreadScreenState extends ConsumerState<ThreadScreen> {
  final TextEditingController _draft = TextEditingController();
  final ScrollController _scroll = ScrollController();
  final GlobalKey _focusMessageKey = GlobalKey();

  Timer? _expiryTimer;
  String? _focusedMessageId;
  String? _focusedApprovalId;
  bool _didInitialScroll = false;
  String? _draftError;
  _SendFailure? _sendFailure;
  ApiFailure? _pauseFailure;
  bool _sending = false;
  bool _pauseBusy = false;
  bool _crisisLinkFailed = false;

  @override
  void initState() {
    super.initState();
    _expiryTimer = Timer.periodic(_expiryTick, (_) {
      if (mounted) {
        setState(() {});
      }
    });
  }

  @override
  void dispose() {
    _expiryTimer?.cancel();
    _draft.dispose();
    _scroll.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final now = ref.watch(threadNowProvider);
    final data = ref.watch(threadControllerProvider(widget.threadId));
    final sessionUser = ref.watch(sessionStateProvider).value?.user;
    final currentUserId = sessionUser?.id ?? '';

    return Scaffold(
      appBar: AppBar(
        automaticallyImplyLeading: false,
        leading: IconButton(
          tooltip: l10n.threadBack,
          icon: const Icon(Icons.arrow_back),
          onPressed: () => context.go('/threads'),
        ),
        title: data.maybeWhen(
          data: (value) => _HeaderTitle(
            title: _threadTitle(value, currentUserId, l10n),
            agentLabel: l10n.threadAgentBadge,
          ),
          orElse: () => _HeaderTitle(
            title: l10n.threadMessagesRegion,
            agentLabel: l10n.threadAgentBadge,
          ),
        ),
        actions: data.maybeWhen(
          data: (value) => _headerActions(context, value),
          orElse: () => const [],
        ),
      ),
      body: SafeArea(
        bottom: false,
        child: Center(
          child: ConstrainedBox(
            constraints: BoxConstraints(maxWidth: _contentWidth(context)),
            child: data.when(
              skipLoadingOnRefresh: true,
              loading: () => _ThreadSkeleton(horizontal: _horizontal(context)),
              error: (error, stack) => _ThreadFailure(
                error: error,
                horizontal: _horizontal(context),
                online: ref.watch(isOnlineProvider) != false,
                onRetry: () =>
                    ref.invalidate(threadControllerProvider(widget.threadId)),
              ),
              data: (value) => _buildContent(
                context,
                value,
                currentUserId,
                sessionUser?.displayName,
                now,
              ),
            ),
          ),
        ),
      ),
    );
  }

  double _contentWidth(BuildContext context) {
    final device = umbraDeviceClassForWidth(MediaQuery.sizeOf(context).width);
    return switch (device) {
      UmbraDeviceClass.mobile => double.infinity,
      UmbraDeviceClass.tablet => context.umbraSpace.space8 * 12,
      UmbraDeviceClass.desktop => context.umbraSpace.space8 * 14,
    };
  }

  double _horizontal(BuildContext context) {
    final device = umbraDeviceClassForWidth(MediaQuery.sizeOf(context).width);
    return device == UmbraDeviceClass.mobile
        ? context.umbraSpace.space5
        : context.umbraSpace.space6;
  }

  List<Widget> _headerActions(BuildContext context, ThreadData data) {
    final l10n = AppLocalizations.of(context);
    final closed = data.thread.status == 'closed' || data.consentEnded;
    final paused = data.thread.status == 'paused';
    final canWithdraw =
        data.thread.kind == 'shadow_shadow' &&
        data.friendship != null &&
        !data.consentEnded;
    final canTakeOver =
        data.thread.kind == 'shadow_shadow' && !data.takenOver && !closed;

    return [
      IconButton(
        tooltip: paused ? l10n.threadResume : l10n.threadPause,
        onPressed: closed || _pauseBusy ? null : _togglePause,
        icon: _pauseBusy
            ? SizedBox(
                width: context.umbraSize.iconMd,
                height: context.umbraSize.iconMd,
                child: const CircularProgressIndicator(strokeWidth: 2),
              )
            : Icon(paused ? Icons.play_arrow : Icons.pause),
      ),
      PopupMenuButton<String>(
        tooltip: l10n.threadOptions,
        onSelected: (value) {
          switch (value) {
            case 'report':
              _openReport();
            case 'withdraw':
              _openWithdraw();
            case 'takeover':
              _openTakeover();
          }
        },
        itemBuilder: (context) => [
          PopupMenuItem(value: 'report', child: Text(l10n.threadReport)),
          if (canWithdraw)
            PopupMenuItem(value: 'withdraw', child: Text(l10n.threadWithdraw)),
          if (canTakeOver)
            PopupMenuItem(value: 'takeover', child: Text(l10n.threadTakeOver)),
          PopupMenuItem(
            enabled: false,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(l10n.threadActionLog),
                Text(
                  l10n.threadActionLogUnavailable,
                  style: context.umbraType.caption.copyWith(
                    color: context.umbraColors.textSecondary,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    ];
  }

  Widget _buildContent(
    BuildContext context,
    ThreadData data,
    String currentUserId,
    String? currentUserName,
    DateTime now,
  ) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final space = tokens.spacing;
    final horizontal = _horizontal(context);
    final counterpart = _counterpart(data, currentUserId);
    final isOwnerShadow = data.thread.kind == 'owner_shadow';
    final shadowName = data.detail.shadows.isEmpty
        ? l10n.threadYourShadow
        : data.detail.shadows.first.name;
    final latest = latestVisibleShadowMessage(
      data.messages,
      currentUserId: currentUserId,
      shadows: data.detail.shadows,
    );
    final approvalId = data.approval?.approval.id;
    if (!_didInitialScroll) {
      _didInitialScroll = true;
      WidgetsBinding.instance.addPostFrameCallback((_) => _scrollToInitial());
    } else if (approvalId != null && approvalId != _focusedApprovalId) {
      _focusedApprovalId = approvalId;
      WidgetsBinding.instance.addPostFrameCallback((_) => _scrollToInitial());
    } else if (latest != null && latest.id != _focusedMessageId) {
      _focusedMessageId = latest.id;
      WidgetsBinding.instance.addPostFrameCallback((_) => _scrollToInitial());
    }

    final crisis = selfHarmHold(data.messages);
    final composerState = composerStateFor(data);

    final pinned = <Widget>[
      if (data.offline)
        ThreadNoticeCard(
          title: l10n.threadOfflineTitle,
          body: l10n.threadOfflineBody,
          tone: ThreadNoticeTone.warning,
        ),
      if (data.consentEnded)
        ThreadNoticeCard(
          title: l10n.threadConsentEndedTitle,
          body: l10n.threadConsentEndedBody,
          tone: ThreadNoticeTone.warning,
        ),
      if (data.takenOver)
        ThreadNoticeCard(
          title: l10n.threadTakenOverTitle,
          body: l10n.threadTakenOverBody,
          tone: ThreadNoticeTone.success,
        ),
      if (data.thread.status == 'paused' && !data.consentEnded)
        ThreadNoticeCard(
          title: l10n.threadPausedTitle,
          body: l10n.threadPausedBody,
          tone: ThreadNoticeTone.warning,
          action: hasOpenHold(data.messages)
              ? Text(l10n.threadPausedSafety)
              : null,
        ),
      if (crisis != null)
        ThreadCrisisResources(
          linkFailed: _crisisLinkFailed,
          onOpenResource: _openCrisisResource,
        ),
      if (_pauseFailure != null)
        ThreadNoticeCard(
          title: l10n.threadActionGeneric,
          body: threadFailureMessage(l10n, _pauseFailure!),
          tone: ThreadNoticeTone.danger,
        ),
    ];

    return Column(
      children: [
        if (pinned.isNotEmpty)
          ConstrainedBox(
            constraints: BoxConstraints(
              maxHeight:
                  MediaQuery.sizeOf(context).height * _pinnedNoticeHeightFactor,
            ),
            child: SingleChildScrollView(
              padding: EdgeInsets.fromLTRB(
                horizontal,
                space.space4,
                horizontal,
                0,
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  for (var index = 0; index < pinned.length; index++) ...[
                    pinned[index],
                    if (index < pinned.length - 1)
                      SizedBox(height: space.space3),
                  ],
                ],
              ),
            ),
          ),
        Expanded(
          child: SingleChildScrollView(
            controller: _scroll,
            padding: EdgeInsets.fromLTRB(
              horizontal,
              space.space4,
              horizontal,
              space.space4,
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                ThreadDisclosureBanner(
                  title: isOwnerShadow
                      ? l10n.threadDisclosureOwnerTitle
                      : l10n.threadDisclosureShadowTitle,
                  body: isOwnerShadow
                      ? l10n.threadDisclosureOwnerBody(shadowName)
                      : l10n.threadDisclosureShadowBody(
                          currentUserName ?? l10n.threadFallbackOwner,
                          counterpart?.displayName ?? l10n.threadFallbackFriend,
                        ),
                ),
                SizedBox(height: space.space4),
                ThreadMessageList(
                  data: data,
                  currentUserId: currentUserId,
                  onContactSupport: _openSupport,
                  focusedMessageKey: _focusMessageKey,
                ),
                if (data.approval != null) ...[
                  ThreadApprovalSheet(
                    data: data,
                    now: now,
                    onDecide: ({required status, edits}) => ref
                        .read(
                          threadControllerProvider(widget.threadId).notifier,
                        )
                        .decideApproval(
                          approvalId: data.approval!.approval.id,
                          status: status,
                          edits: edits,
                        ),
                    onRequestFresh: () {
                      setState(() {
                        _draft.text = l10n.threadApprovalFreshMessage;
                        _draftError = null;
                      });
                    },
                  ),
                  SizedBox(height: space.space4),
                ],
                if (data.queuedMessageIds.isNotEmpty) ...[
                  ThreadNoticeCard(
                    title: l10n.threadQueuedTitle,
                    body: l10n.threadQueuedBody,
                    tone: ThreadNoticeTone.warning,
                  ),
                  SizedBox(height: space.space4),
                ],
                if (data.replayFailure != null) ...[
                  ThreadNoticeCard(
                    title: l10n.threadActionGeneric,
                    body: threadFailureMessage(l10n, data.replayFailure!),
                    tone: ThreadNoticeTone.danger,
                  ),
                  SizedBox(height: space.space4),
                ],
                if (_sendFailure != null) ...[
                  ThreadNoticeCard(
                    title: l10n.threadActionGeneric,
                    body: threadFailureMessage(l10n, _sendFailure!.failure),
                    tone: ThreadNoticeTone.danger,
                    action: Wrap(
                      spacing: space.space2,
                      children: [
                        TextButton(
                          onPressed: _retrySend,
                          child: Text(l10n.threadActionRetry),
                        ),
                        TextButton(
                          onPressed: () => setState(() => _sendFailure = null),
                          child: Text(l10n.threadActionDismiss),
                        ),
                      ],
                    ),
                  ),
                  SizedBox(height: space.space4),
                ],
              ],
            ),
          ),
        ),
        _Composer(
          controller: _draft,
          state: composerState,
          offline: data.offline,
          sending: _sending,
          error: _draftError,
          onChanged: () {
            if (_draftError != null) {
              setState(() => _draftError = null);
            }
          },
          onSend: _send,
        ),
      ],
    );
  }

  ThreadUserSummary? _counterpart(ThreadData data, String currentUserId) {
    for (final user in data.detail.users) {
      if (user.id != currentUserId) {
        return user;
      }
    }
    return null;
  }

  String _threadTitle(
    ThreadData data,
    String currentUserId,
    AppLocalizations l10n,
  ) {
    if (data.thread.kind == 'owner_shadow') {
      return data.detail.shadows.isEmpty
          ? l10n.threadYourShadow
          : data.detail.shadows.first.name;
    }
    return _counterpart(data, currentUserId)?.displayName ??
        l10n.threadFallbackFriend;
  }

  /// Brings the latest agent message and the control after it into the first
  /// view. With an approval the message is aligned to the top so the decision
  /// sheet that follows it stays on screen; otherwise the newest content sits
  /// at the end of the list.
  void _scrollToInitial() {
    if (!_scroll.hasClients) {
      return;
    }
    // The focused message owns the first view; the approval or held notice
    // that follows it stays directly below.
    final target = _focusMessageKey.currentContext;
    if (target != null) {
      Scrollable.ensureVisible(target, alignment: 0.02);
      return;
    }
    _scroll.jumpTo(_scroll.position.maxScrollExtent);
  }

  /// Keeps a just-sent message in view with the rest of the latest exchange.
  void _scrollToEnd() {
    if (!_scroll.hasClients) {
      return;
    }
    _scroll.jumpTo(_scroll.position.maxScrollExtent);
  }

  Future<void> _togglePause() async {
    setState(() {
      _pauseBusy = true;
      _pauseFailure = null;
    });
    final result = await ref
        .read(threadControllerProvider(widget.threadId).notifier)
        .togglePause();
    if (!mounted) {
      return;
    }
    setState(() {
      _pauseBusy = false;
      _pauseFailure = result.failure;
    });
    if (result.isQueued) {
      _showQueued();
    }
  }

  Future<void> _send() async {
    final l10n = AppLocalizations.of(context);
    if (_sending) {
      return;
    }
    final body = _draft.text.trim();
    if (body.isEmpty) {
      setState(() => _draftError = l10n.threadComposerEmpty);
      return;
    }
    if (body.length > 4000) {
      setState(() => _draftError = l10n.threadComposerTooLong);
      return;
    }
    setState(() {
      _sending = true;
      _draftError = null;
      _sendFailure = null;
    });
    _draft.clear();
    final key = DateTime.now().microsecondsSinceEpoch.toString();
    final result = await ref
        .read(threadControllerProvider(widget.threadId).notifier)
        .sendMessage(body, idempotencyKey: key);
    if (!mounted) {
      return;
    }
    setState(() {
      _sending = false;
      if (!result.isSuccess && !result.isQueued) {
        _sendFailure = _SendFailure(
          body: body,
          idempotencyKey: key,
          failure: result.failure!,
        );
        _draft.text = body;
      }
    });
    if (result.isSuccess || result.isQueued) {
      WidgetsBinding.instance.addPostFrameCallback((_) => _scrollToEnd());
    }
  }

  Future<void> _retrySend() async {
    final failure = _sendFailure;
    if (failure == null || _sending) {
      return;
    }
    setState(() {
      _sending = true;
      _sendFailure = null;
      _draftError = null;
    });
    _draft.clear();
    final result = await ref
        .read(threadControllerProvider(widget.threadId).notifier)
        .sendMessage(failure.body, idempotencyKey: failure.idempotencyKey);
    if (!mounted) {
      return;
    }
    setState(() {
      _sending = false;
      if (!result.isSuccess && !result.isQueued) {
        _sendFailure = failure;
        _draft.text = failure.body;
      }
    });
    if (result.isSuccess || result.isQueued) {
      WidgetsBinding.instance.addPostFrameCallback((_) => _scrollToEnd());
    }
  }

  Future<void> _openReport() async {
    final controller = ref.read(
      threadControllerProvider(widget.threadId).notifier,
    );
    await showDialog<void>(
      context: context,
      builder: (context) => ThreadReportDialog(
        onSubmit: ({required category, required detail}) =>
            controller.submitReport(category: category, detail: detail),
      ),
    );
  }

  Future<void> _openWithdraw() async {
    final controller = ref.read(
      threadControllerProvider(widget.threadId).notifier,
    );
    final result = await showDialog<ThreadActionResult<ThreadFriendship>>(
      context: context,
      builder: (context) =>
          ThreadWithdrawDialog(onConfirm: controller.withdrawConsent),
    );
    if (!mounted || result == null) {
      return;
    }
    if (result.isQueued) {
      final l10n = AppLocalizations.of(context);
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(l10n.threadWithdrawQueued)));
    }
  }

  Future<void> _openTakeover() async {
    final controller = ref.read(
      threadControllerProvider(widget.threadId).notifier,
    );
    await showDialog<ThreadActionResult<ThreadDetailEntity>>(
      context: context,
      builder: (context) =>
          ThreadTakeoverDialog(onConfirm: controller.takeOver),
    );
  }

  void _showQueued() {
    final l10n = AppLocalizations.of(context);
    ScaffoldMessenger.of(context)
        .showSnackBar(SnackBar(content: Text(l10n.threadQueuedTitle)));
  }

  Future<void> _openSupport() async {
    var opened = false;
    try {
      opened = await launchUrl(Uri(scheme: 'mailto', path: _supportEmail));
    } catch (_) {
      opened = false;
    }
    if (!opened && mounted) {
      final l10n = AppLocalizations.of(context);
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(l10n.threadSupportEmail)));
    }
  }

  Future<void> _openCrisisResource() async {
    var opened = false;
    try {
      opened = await launchUrl(
        Uri.parse(_crisisResourceUrl),
        mode: LaunchMode.externalApplication,
      );
    } catch (_) {
      opened = false;
    }
    if (!mounted) {
      return;
    }
    if (!opened) {
      setState(() => _crisisLinkFailed = true);
    }
  }
}

class _SendFailure {
  const _SendFailure({
    required this.body,
    required this.idempotencyKey,
    required this.failure,
  });

  final String body;
  final String idempotencyKey;
  final ApiFailure failure;
}

class _HeaderTitle extends StatelessWidget {
  const _HeaderTitle({required this.title, required this.agentLabel});

  final String title;
  final String agentLabel;

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Flexible(
          child: Text(title, maxLines: 1, overflow: TextOverflow.ellipsis),
        ),
        SizedBox(width: context.umbraSpace.space2),
        UmbraStatusBadge(label: agentLabel, tone: UmbraBadgeTone.accent),
      ],
    );
  }
}

class _Composer extends StatelessWidget {
  const _Composer({
    required this.controller,
    required this.state,
    required this.offline,
    required this.sending,
    required this.error,
    required this.onChanged,
    required this.onSend,
  });

  final TextEditingController controller;
  final ThreadComposerState state;
  final bool offline;
  final bool sending;
  final String? error;
  final VoidCallback onChanged;
  final VoidCallback onSend;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final editable = state == ThreadComposerState.editable;

    final helper = switch (state) {
      ThreadComposerState.readOnly => l10n.threadComposerReadOnly,
      ThreadComposerState.paused => l10n.threadComposerPaused,
      ThreadComposerState.editable when offline =>
        l10n.threadComposerOfflineNote,
      ThreadComposerState.editable => null,
    };

    return Container(
      padding: EdgeInsets.fromLTRB(
        space.space4,
        space.space3,
        space.space4,
        space.space3,
      ),
      decoration: BoxDecoration(
        color: colors.surface,
        border: Border(top: BorderSide(color: colors.border)),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.end,
        children: [
          Expanded(
            child: TextField(
              controller: controller,
              enabled: editable && !sending,
              minLines: 1,
              maxLines: 5,
              maxLength: 4000,
              textInputAction: TextInputAction.newline,
              buildCounter: (
                context, {
                required currentLength,
                required isFocused,
                required maxLength,
              }) => null,
              onChanged: (_) => onChanged(),
              decoration: InputDecoration(
                labelText: l10n.threadComposerLabel,
                hintText: l10n.threadComposerHint,
                errorText: error,
                helperText: helper,
                helperMaxLines: 2,
              ),
            ),
          ),
          SizedBox(width: space.space3),
          ValueListenableBuilder<TextEditingValue>(
            valueListenable: controller,
            builder: (context, value, child) {
              final hasDraft = value.text.trim().isNotEmpty;
              return FilledButton(
                onPressed: editable && !sending && hasDraft ? onSend : null,
                style: FilledButton.styleFrom(
                  minimumSize: Size(0, tokens.sizing.buttonHeight),
                ),
                child: sending
                    ? SizedBox(
                        width: tokens.sizing.iconSm,
                        height: tokens.sizing.iconSm,
                        child: const CircularProgressIndicator(strokeWidth: 2),
                      )
                    : Text(
                        offline
                            ? l10n.threadComposerQueue
                            : l10n.threadComposerSend,
                      ),
              );
            },
          ),
        ],
      ),
    );
  }
}

class _ThreadSkeleton extends StatelessWidget {
  const _ThreadSkeleton({required this.horizontal});

  final double horizontal;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final space = tokens.spacing;

    return Semantics(
      label: l10n.threadLoading,
      child: ListView(
        padding: EdgeInsets.fromLTRB(
          horizontal,
          space.space4,
          horizontal,
          space.space8,
        ),
        children: [
          UmbraSkeletonBox(height: space.space8),
          SizedBox(height: space.space4),
          for (var index = 0; index < 4; index++) ...[
            Align(
              alignment: index.isEven
                  ? Alignment.centerLeft
                  : Alignment.centerRight,
              child: UmbraSkeletonBox(
                height: space.space7,
                width: space.space8 * 5,
              ),
            ),
            SizedBox(height: space.space3),
          ],
          SizedBox(height: space.space4),
          UmbraSkeletonBox(height: tokens.sizing.inputHeight),
        ],
      ),
    );
  }
}

class _ThreadFailure extends StatelessWidget {
  const _ThreadFailure({
    required this.error,
    required this.horizontal,
    required this.online,
    required this.onRetry,
  });

  final Object error;
  final double horizontal;
  final bool online;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final space = context.umbraSpace;
    final failure = error is ApiException
        ? (error as ApiException).failure
        : null;
    final notFound = failure is NotFoundFailure;
    final offline = !online;

    final headline = offline
        ? l10n.threadErrorOfflineTitle
        : notFound
        ? l10n.threadNotFoundTitle
        : l10n.threadErrorTitle;
    final body = offline
        ? l10n.threadErrorOfflineBody
        : notFound
        ? l10n.threadNotFoundBody
        : l10n.threadErrorBody;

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
          headline: headline,
          body: body,
          actionLabel: l10n.threadErrorRetry,
          onAction: onRetry,
        ),
        Center(
          child: TextButton(
            onPressed: () => context.go('/threads'),
            child: Text(l10n.threadErrorBack),
          ),
        ),
      ],
    );
  }
}
