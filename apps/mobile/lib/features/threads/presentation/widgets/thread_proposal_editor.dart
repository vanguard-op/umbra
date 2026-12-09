import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../controllers/thread_controller.dart';
import '../../data/thread_models.dart';

/// The Screen 8 proposal draft editor (FEAT-004, Flow 12).
///
/// It edits the opening message before the thread opens and blocks until the
/// owner saves or cancels. A draft above 4,000 characters shows its count and
/// keeps Save disabled; a failed save keeps the sheet open with an inline
/// error and the text intact.
abstract final class ThreadProposalEditorSheet {
  static Future<bool?> show(
    BuildContext context, {
    required String threadId,
    required ThreadProposalCardEntity card,
  }) {
    final l10n = AppLocalizations.of(context);
    return UmbraSheet.show<bool>(
      context,
      title: l10n.threadProposalEditorTitle,
      subtitle: l10n.threadProposalEditorNote,
      child: _ThreadProposalEditorBody(threadId: threadId, card: card),
    );
  }
}

class _ThreadProposalEditorBody extends ConsumerStatefulWidget {
  const _ThreadProposalEditorBody({
    required this.threadId,
    required this.card,
  });

  final String threadId;
  final ThreadProposalCardEntity card;

  @override
  ConsumerState<_ThreadProposalEditorBody> createState() =>
      _ThreadProposalEditorBodyState();
}

class _ThreadProposalEditorBodyState
    extends ConsumerState<_ThreadProposalEditorBody> {
  static const int _maxLength = 4000;

  late final TextEditingController _controller = TextEditingController(
    text: widget.card.proposal.draftBody,
  );
  bool _saving = false;
  bool _failed = false;

  @override
  void initState() {
    super.initState();
    _controller.addListener(_onChanged);
  }

  @override
  void dispose() {
    _controller
      ..removeListener(_onChanged)
      ..dispose();
    super.dispose();
  }

  void _onChanged() {
    if (_failed) {
      setState(() => _failed = false);
    } else {
      setState(() {});
    }
  }

  bool get _tooLong => _controller.text.characters.length > _maxLength;

  bool get _canSave {
    final text = _controller.text.trim();
    return text.isNotEmpty && !_tooLong && !_saving;
  }

  Future<void> _save() async {
    if (!_canSave) {
      return;
    }
    setState(() {
      _saving = true;
      _failed = false;
    });
    final result = await ref
        .read(threadControllerProvider(widget.threadId).notifier)
        .editThreadProposal(
          widget.card.proposal.id,
          _controller.text,
        );
    if (!mounted) {
      return;
    }
    if (result.failure == null) {
      Navigator.of(context).pop(true);
      return;
    }
    setState(() {
      _saving = false;
      _failed = true;
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final length = _controller.text.characters.length;

    return SingleChildScrollView(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          UmbraField(
            controller: _controller,
            label: l10n.threadProposalDraftLabel,
            hint: l10n.threadProposalEditorHint,
            maxLines: 8,
            minLines: 4,
            enabled: !_saving,
            errorText: _tooLong ? l10n.threadProposalEditorLong : null,
          ),
          SizedBox(height: spacing.space1),
          Text(
            l10n.threadProposalEditorCount(length),
            textAlign: TextAlign.end,
            style: type.caption.copyWith(
              color: _tooLong ? colors.clay700 : colors.textSecondary,
            ),
          ),
          if (_failed) ...[
            SizedBox(height: spacing.space3),
            UmbraInlineNotice(
              message: l10n.threadProposalEditorError,
              tone: UmbraNoticeTone.danger,
              liveRegion: true,
            ),
          ],
          SizedBox(height: spacing.space4),
          Wrap(
            alignment: WrapAlignment.end,
            spacing: spacing.space2,
            runSpacing: spacing.space2,
            children: [
              UmbraButton(
                label: l10n.threadProposalEditorCancel,
                variant: UmbraButtonVariant.ghost,
                onPressed: _saving
                    ? null
                    : () => Navigator.of(context).pop(false),
              ),
              UmbraButton(
                label: l10n.threadProposalEditorSave,
                onPressed: _canSave ? _save : null,
                loading: _saving,
              ),
            ],
          ),
        ],
      ),
    );
  }
}
