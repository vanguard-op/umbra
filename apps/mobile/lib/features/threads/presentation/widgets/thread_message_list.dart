import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/thread_models.dart';
import '../../data/thread_selection.dart';
import '../thread_layout.dart';
import 'thread_disclosure.dart';
import 'thread_message_tile.dart';

/// The thread history, oldest at the top and the latest agent message at the
/// bottom where the reading ends (Screen 8 Visual Focus).
///
/// Safety notices and the approval control are footer items so they arrive
/// after the latest message instead of competing with it above the fold.
class ThreadMessageList extends StatefulWidget {
  const ThreadMessageList({
    super.key,
    required this.data,
    required this.currentUserId,
    required this.now,
    required this.onContactSupport,
    this.footer = const [],
  });

  final ThreadData data;
  final String currentUserId;
  final DateTime now;
  final VoidCallback onContactSupport;
  final List<Widget> footer;

  @override
  State<ThreadMessageList> createState() => _ThreadMessageListState();
}

class _ThreadMessageListState extends State<ThreadMessageList> {
  final ScrollController _controller = ScrollController();

  @override
  void initState() {
    super.initState();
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
  void dispose() {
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

    return Semantics(
      container: true,
      label: l10n.threadMessagesRegion,
      child: ListView(
        controller: _controller,
        padding: EdgeInsets.fromLTRB(
          threadGutter(context),
          spacing.space4,
          threadGutter(context),
          spacing.space4,
        ),
        children: [
          if (ordered.isEmpty) const ThreadEmptyPrompt(),
          for (var index = 0; index < ordered.length; index++)
            ThreadMessageTile(
              item: ordered[index],
              data: widget.data,
              currentUserId: widget.currentUserId,
              now: widget.now,
              showHeader: _startsGroup(
                ordered[index],
                index > 0 ? ordered[index - 1] : null,
              ),
              focused: ordered[index].message.id == focusId,
              onContactSupport: widget.onContactSupport,
            ),
          for (var index = 0; index < widget.footer.length; index++) ...[
            SizedBox(height: spacing.space3),
            widget.footer[index],
          ],
        ],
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
