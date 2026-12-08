import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../memory/data/memory_format.dart';
import '../../../memory/data/memory_models.dart';
import '../../controllers/thread_controller.dart';
import '../thread_format.dart';

/// The Screen 8 memory proposal editor (FEAT-002).
///
/// It edits the statement before it is saved and blocks until the owner saves or
/// cancels. Saving keeps the memory proposed; Confirm on the card still makes it
/// active. A statement above 500 characters shows its count and keeps Save
/// disabled, and a failed save keeps the sheet open with an inline error.
abstract final class MemoryProposalEditorSheet {
  static Future<bool?> show(
    BuildContext context, {
    required ShadowMemory proposal,
    required String threadId,
    DateTime? sourceTime,
  }) {
    final l10n = AppLocalizations.of(context);
    return UmbraSheet.show<bool>(
      context,
      title: l10n.threadMemoryEditorTitle,
      child: _MemoryProposalEditorBody(
        proposal: proposal,
        threadId: threadId,
        sourceTime: sourceTime,
      ),
    );
  }
}

class _MemoryProposalEditorBody extends ConsumerStatefulWidget {
  const _MemoryProposalEditorBody({
    required this.proposal,
    required this.threadId,
    this.sourceTime,
  });

  final ShadowMemory proposal;
  final String threadId;
  final DateTime? sourceTime;

  @override
  ConsumerState<_MemoryProposalEditorBody> createState() =>
      _MemoryProposalEditorBodyState();
}

class _MemoryProposalEditorBodyState
    extends ConsumerState<_MemoryProposalEditorBody> {
  late final TextEditingController _contentController;
  bool _submitting = false;
  bool _failed = false;

  @override
  void initState() {
    super.initState();
    _contentController = TextEditingController(text: widget.proposal.content);
  }

  @override
  void dispose() {
    _contentController.dispose();
    super.dispose();
  }

  bool get _tooLong => _contentController.text.characters.length > 500;

  bool get _canSave {
    final text = _contentController.text.trim();
    return text.isNotEmpty && !_tooLong && !_submitting;
  }

  Future<void> _save() async {
    if (!_canSave) {
      return;
    }
    setState(() {
      _submitting = true;
      _failed = false;
    });
    final result = await ref
        .read(threadControllerProvider(widget.threadId).notifier)
        .editProposal(_contentController.text);
    if (!mounted) {
      return;
    }
    if (result.failure == null) {
      Navigator.of(context).pop(true);
      return;
    }
    setState(() {
      _submitting = false;
      _failed = true;
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final length = _contentController.text.characters.length;
    final sourceTime = widget.sourceTime;

    return SingleChildScrollView(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Wrap(
            spacing: spacing.space2,
            runSpacing: spacing.space1,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              UmbraBadge(
                label: memoryKindLabel(l10n, widget.proposal.kind),
                tone: UmbraBadgeTone.info,
              ),
              if (sourceTime != null)
                Text(
                  l10n.threadMemoryProposalSource(
                    formatMessageTime(l10n, sourceTime),
                  ),
                  style: type.caption.copyWith(color: colors.textSecondary),
                ),
            ],
          ),
          SizedBox(height: spacing.space3),
          UmbraField(
            label: l10n.memoryContentLabel,
            hint: l10n.memoryContentHint,
            controller: _contentController,
            minLines: 3,
            maxLines: 5,
            errorText: _tooLong ? l10n.memoryLongError : null,
            onChanged: (_) => setState(() {}),
          ),
          SizedBox(height: spacing.space1),
          Text(
            l10n.memoryCount(length),
            textAlign: TextAlign.end,
            style: type.caption.copyWith(
              color: _tooLong ? colors.crimson700 : colors.textSecondary,
            ),
          ),
          SizedBox(height: spacing.space2),
          Text(
            l10n.threadMemoryEditorNote,
            style: type.caption.copyWith(color: colors.textSecondary),
          ),
          if (_failed) ...[
            SizedBox(height: spacing.space3),
            UmbraInlineNotice(
              message: l10n.threadMemoryWriteError,
              tone: UmbraNoticeTone.danger,
              liveRegion: true,
            ),
          ],
          SizedBox(height: spacing.space5),
          Wrap(
            alignment: WrapAlignment.end,
            spacing: spacing.space3,
            runSpacing: spacing.space2,
            children: [
              UmbraButton(
                label: l10n.memoryCancel,
                variant: UmbraButtonVariant.ghost,
                onPressed: _submitting
                    ? null
                    : () => Navigator.of(context).pop(),
              ),
              UmbraButton(
                label: l10n.memorySave,
                loading: _submitting,
                onPressed: _canSave ? _save : null,
              ),
            ],
          ),
        ],
      ),
    );
  }
}
