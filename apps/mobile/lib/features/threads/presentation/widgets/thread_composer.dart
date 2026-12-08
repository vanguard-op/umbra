import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/thread_selection.dart';
import '../thread_layout.dart';

/// The owner's composer, pinned to the bottom of Screen 8 (FEAT-004).
///
/// It sits in its own bar above the safe area so the timeline, the empty
/// prompt, and the approval card scroll above it; opening the keyboard shrinks
/// the timeline and leaves the composer in place. It stays secondary to the
/// latest agent message and the approval control, validates the declared
/// message limit, and reports an offline write as queued rather than sent.
class ThreadComposer extends StatefulWidget {
  const ThreadComposer({
    super.key,
    required this.state,
    required this.offline,
    required this.onSend,
  });

  final ThreadComposerState state;
  final bool offline;

  /// Returns true when the write was accepted (sent or queued), so the draft
  /// clears; false keeps the text for another try.
  final Future<bool> Function(String body) onSend;

  @override
  State<ThreadComposer> createState() => _ThreadComposerState();
}

class _ThreadComposerState extends State<ThreadComposer> {
  static const int _maxLength = 4000;
  final TextEditingController _controller = TextEditingController();
  bool _sending = false;
  String? _validation;

  @override
  void initState() {
    super.initState();
    _controller.addListener(_onTextChanged);
  }

  @override
  void dispose() {
    _controller
      ..removeListener(_onTextChanged)
      ..dispose();
    super.dispose();
  }

  void _onTextChanged() {
    if (_validation != null) {
      setState(() => _validation = null);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;

    final content = widget.state == ThreadComposerState.readOnly
        ? Padding(
            padding: EdgeInsets.all(spacing.space4),
            child: UmbraInlineNotice(
              message: l10n.threadComposerReadOnly,
              tone: UmbraNoticeTone.neutral,
              icon: Icons.lock_outline,
            ),
          )
        : _composer(context, l10n);

    return DecoratedBox(
      decoration: BoxDecoration(
        color: colors.surface,
        border: Border(top: BorderSide(color: colors.border)),
      ),
      child: Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: threadReadingWidth(context)),
          child: content,
        ),
      ),
    );
  }

  Widget _composer(BuildContext context, AppLocalizations l10n) {
    final spacing = context.umbraSpace;
    final paused = widget.state == ThreadComposerState.paused;
    final tooLong = _controller.text.length > _maxLength;
    final error = tooLong ? l10n.threadComposerTooLong : _validation;

    return ValueListenableBuilder<TextEditingValue>(
      valueListenable: _controller,
      builder: (context, value, child) {
        final canSend =
            !_sending &&
            !paused &&
            value.text.trim().isNotEmpty &&
            value.text.length <= _maxLength;
        return Padding(
          padding: EdgeInsets.fromLTRB(
            threadGutter(context),
            spacing.space2,
            threadGutter(context),
            spacing.space3,
          ),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Expanded(
                child: UmbraField(
                  controller: _controller,
                  label: l10n.threadComposerLabel,
                  hint: l10n.threadComposerHint,
                  maxLines: 4,
                  minLines: 1,
                  enabled: !paused && !_sending,
                  errorText: error,
                  helper: paused
                      ? l10n.threadComposerPaused
                      : widget.offline
                      ? l10n.threadComposerOfflineNote
                      : null,
                ),
              ),
              SizedBox(width: spacing.space2),
              UmbraButton(
                label: widget.offline
                    ? l10n.threadComposerQueue
                    : l10n.threadComposerSend,
                onPressed: canSend ? _send : null,
                icon: widget.offline
                    ? Icons.schedule_send
                    : Icons.send_outlined,
                loading: _sending,
              ),
            ],
          ),
        );
      },
    );
  }

  Future<void> _send() async {
    final l10n = AppLocalizations.of(context);
    final body = _controller.text.trim();
    if (body.isEmpty) {
      setState(() => _validation = l10n.threadComposerEmpty);
      return;
    }
    if (body.length > _maxLength) {
      setState(() => _validation = l10n.threadComposerTooLong);
      return;
    }
    setState(() {
      _sending = true;
      _validation = null;
    });
    final accepted = await widget.onSend(body);
    if (!mounted) {
      return;
    }
    setState(() {
      _sending = false;
      if (accepted) {
        _controller.clear();
      }
    });
  }
}
