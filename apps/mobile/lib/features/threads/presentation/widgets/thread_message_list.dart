import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/thread_models.dart';
import '../../data/thread_selection.dart';
import '../thread_format.dart';
import '../thread_layout.dart';
import 'thread_disclosure.dart';
import 'thread_message_tile.dart';

/// The thread history, oldest at the top and the latest agent message at the
/// bottom where the reading ends (Screen 8 Visual Focus).
///
/// Senders group under one label, days separate the timeline, and safety
/// notices and the approval control are footer items so they arrive after the
/// latest message instead of competing with it above the fold.
class ThreadMessageList extends StatefulWidget {
  const ThreadMessageList({
    super.key,
    required this.data,
    required this.currentUserId,
    required this.onContactSupport,
    required this.onOpenProfile,
    this.footer = const [],
  });

  final ThreadData data;
  final String currentUserId;
  final VoidCallback onContactSupport;

  /// Opens the shadow profile of the shadow a message names (Screen 28
  /// Message header; FEAT-009).
  final ValueChanged<String> onOpenProfile;
  final List<Widget> footer;

  @override
  State<ThreadMessageList> createState() => _ThreadMessageListState();
}

class _ThreadMessageListState extends State<ThreadMessageList>
    with WidgetsBindingObserver {
  final ScrollController _controller = ScrollController();

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _scheduleJump();
  }

  @override
  void didUpdateWidget(ThreadMessageList oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.data.messages.length != widget.data.messages.length ||
        oldWidget.footer.length != widget.footer.length) {
      _scheduleJump();
    }
  }

  @override
  void didChangeMetrics() {
    // The composer is pinned; when the keyboard opens the timeline shrinks and
    // the latest message stays in view rather than drifting behind it.
    _scheduleJump();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _controller.dispose();
    super.dispose();
  }

  void _scheduleJump() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted || !_controller.hasClients) {
        return;
      }
      _controller.jumpTo(_controller.position.maxScrollExtent);
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final ordered = chronologicalThreadMessages(widget.data.messages);
    final focusId = latestVisibleShadowMessage(
      widget.data.messages,
      currentUserId: widget.currentUserId,
      shadows: widget.data.detail.shadows,
    )?.id;

    final children = <Widget>[];
    String? previousDay;
    ThreadMessageItem? previous;
    for (final item in ordered) {
      final day = messageDayKey(item.message.createdAt);
      final startsDay = day != previousDay;
      if (startsDay) {
        children.add(
          _DayDivider(label: formatMessageDay(l10n, item.message.createdAt)),
        );
      }
      children.add(
        ThreadMessageTile(
          item: item,
          data: widget.data,
          currentUserId: widget.currentUserId,
          showHeader: startsDay || _startsGroup(item, previous),
          focused: item.message.id == focusId,
          onContactSupport: widget.onContactSupport,
          onOpenProfile: widget.onOpenProfile,
        ),
      );
      previousDay = day;
      previous = item;
    }

    final footer = <Widget>[
      for (final item in widget.footer) ...[
        SizedBox(height: spacing.space3),
        item,
      ],
    ];
    final padding = EdgeInsets.fromLTRB(
      threadGutter(context),
      spacing.space2,
      threadGutter(context),
      spacing.space4,
    );

    // An empty timeline centres the prompt and the decision card in the space
    // above the pinned composer instead of leaving the first view half blank.
    if (ordered.isEmpty) {
      return Semantics(
        container: true,
        label: l10n.threadMessagesRegion,
        child: CustomScrollView(
          controller: _controller,
          slivers: [
            SliverPadding(
              padding: padding,
              sliver: SliverFillRemaining(
                hasScrollBody: false,
                child: Center(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      ThreadEmptyPrompt(session: widget.data.isOwnerShadow),
                      ...footer,
                    ],
                  ),
                ),
              ),
            ),
          ],
        ),
      );
    }

    return Semantics(
      container: true,
      label: l10n.threadMessagesRegion,
      child: ListView(
        controller: _controller,
        padding: padding,
        children: [...children, ...footer],
      ),
    );
  }

  /// A new sender or a longer pause opens a new sender header. Five minutes is
  /// the grouping window the message list uses, not a design value.
  static const Duration _groupWindow = Duration(minutes: 5);

  bool _startsGroup(ThreadMessageItem item, ThreadMessageItem? previous) {
    if (previous == null) {
      return true;
    }
    final message = item.message;
    final earlier = previous.message;
    if (message.senderType != earlier.senderType ||
        message.senderUserId != earlier.senderUserId ||
        message.senderShadowId != earlier.senderShadowId) {
      return true;
    }
    return message.createdAt.difference(earlier.createdAt) > _groupWindow;
  }
}

/// The quiet day marker between message days (Screen 8 Message list).
class _DayDivider extends StatelessWidget {
  const _DayDivider({required this.label});

  final String label;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    return Padding(
      padding: EdgeInsets.symmetric(vertical: spacing.space3),
      child: Row(
        children: [
          Expanded(
            child: Divider(height: spacing.space1, color: colors.border),
          ),
          Padding(
            padding: EdgeInsets.symmetric(horizontal: spacing.space2),
            child: Text(
              label,
              style: type.caption.copyWith(color: colors.textSecondary),
            ),
          ),
          Expanded(
            child: Divider(height: spacing.space1, color: colors.border),
          ),
        ],
      ),
    );
  }
}
