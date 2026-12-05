import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/api/api_failure.dart';
import '../../../../core/widgets/umbra_state_views.dart';
import '../../../../l10n/app_localizations.dart';
import '../../controllers/memory_controller.dart';
import '../../data/memory_format.dart';
import '../../data/memory_models.dart';

/// What the editor sheet returns to Screen 17.
sealed class MemorySheetResult {
  const MemorySheetResult();
}

/// The memory was created or corrected and the list already holds it.
final class MemorySaved extends MemorySheetResult {
  const MemorySaved();
}

/// The owner asked to delete the memory being edited.
final class MemoryDeleteRequested extends MemorySheetResult {
  const MemoryDeleteRequested(this.memory);

  final ShadowMemory memory;
}

/// The owner opened the conversation the memory came from.
final class MemoryOpenSource extends MemorySheetResult {
  const MemoryOpenSource(this.threadId);

  final String threadId;
}

/// Add and edit sheet for Screen 17 (FEAT-002).
///
/// The statement owns the sheet and the character count sits with it. A
/// proposed memory is confirmed by saving; the server keeps the prior text as
/// corrected when the statement changes.
class MemoryEditorSheet extends ConsumerStatefulWidget {
  const MemoryEditorSheet({super.key, this.memory});

  /// Null adds a memory; a value edits and can delete it.
  final ShadowMemory? memory;

  @override
  ConsumerState<MemoryEditorSheet> createState() => _MemoryEditorSheetState();
}

class _MemoryEditorSheetState extends ConsumerState<MemoryEditorSheet> {
  static const _maxLength = 500;

  late final TextEditingController _content;
  late String _kind;
  bool _saving = false;
  ApiFailure? _failure;

  bool get _isEditing => widget.memory != null;

  @override
  void initState() {
    super.initState();
    _kind = widget.memory?.kind ?? 'fact';
    _content = TextEditingController(text: widget.memory?.content ?? '');
  }

  @override
  void dispose() {
    _content.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final memory = widget.memory;
    final content = _content.text.trim();
    final length = _content.text.characters.length;
    final tooLong = length > _maxLength;
    final canSave = !_saving && content.isNotEmpty && !tooLong;
    final confirm = memory?.status == 'proposed';
    final inset = space.space5;

    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
      child: SingleChildScrollView(
        padding: EdgeInsets.all(inset),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Expanded(
                  child: Semantics(
                    header: true,
                    child: Text(
                      _isEditing ? l10n.memoryEditTitle : l10n.memoryAddTitle,
                      style: tokens.typography.heading2.copyWith(
                        color: colors.textPrimary,
                      ),
                    ),
                  ),
                ),
                IconButton(
                  tooltip: l10n.memoryCancel,
                  onPressed: _saving ? null : () => Navigator.of(context).pop(),
                  icon: const Icon(Icons.close),
                ),
              ],
            ),
            SizedBox(height: space.space3),
            if (_isEditing)
              Row(
                children: [
                  Text(
                    '${l10n.memoryKindLabel}: '
                    '${memoryKindLabel(l10n, memory!.kind)}',
                    style: tokens.typography.label.copyWith(
                      color: colors.textSecondary,
                    ),
                  ),
                  if (memory.status == 'proposed') ...[
                    SizedBox(width: space.space2),
                    UmbraStatusBadge(
                      label: l10n.memoryStatusProposed,
                      tone: UmbraBadgeTone.accent,
                    ),
                  ],
                ],
              )
            else
              DropdownButtonFormField<String>(
                initialValue: _kind,
                isExpanded: true,
                decoration: InputDecoration(labelText: l10n.memoryKindLabel),
                items: [
                  for (final kind in memoryKinds)
                    DropdownMenuItem(
                      value: kind,
                      child: Text(memoryKindLabel(l10n, kind)),
                    ),
                ],
                onChanged: _saving
                    ? null
                    : (next) {
                        if (next != null) {
                          setState(() => _kind = next);
                        }
                      },
              ),
            SizedBox(height: space.space4),
            TextField(
              key: const ValueKey('memory-content'),
              controller: _content,
              enabled: !_saving,
              minLines: 4,
              maxLines: 6,
              textCapitalization: TextCapitalization.sentences,
              onChanged: (_) => setState(() {}),
              decoration: InputDecoration(
                labelText: l10n.memoryContentLabel,
                hintText: l10n.memoryContentHint,
                helperText: l10n.memoryContentHint,
                helperMaxLines: 2,
                errorText: tooLong ? l10n.memoryLongError : null,
              ),
            ),
            SizedBox(height: space.space1),
            Align(
              alignment: AlignmentDirectional.centerEnd,
              child: Text(
                l10n.memoryCount(length),
                style: tokens.typography.caption.copyWith(
                  color: tooLong ? colors.crimson700 : colors.textSecondary,
                ),
              ),
            ),
            if (confirm) ...[
              SizedBox(height: space.space2),
              Text(
                l10n.memoryProposedNote,
                style: tokens.typography.caption.copyWith(
                  color: colors.textSecondary,
                ),
              ),
            ],
            if (_isEditing) ...[
              SizedBox(height: space.space3),
              _SourceRow(
                memory: memory!,
                onOpen: (threadId) =>
                    Navigator.of(context).pop(MemoryOpenSource(threadId)),
              ),
            ],
            if (_failure != null) ...[
              SizedBox(height: space.space3),
              UmbraInlineError(
                message: l10n.memorySaveError,
                retryLabel: l10n.retryLabel,
                onRetry: _save,
              ),
            ],
            SizedBox(height: space.space4),
            Wrap(
              spacing: space.space2,
              runSpacing: space.space2,
              alignment: WrapAlignment.spaceBetween,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                if (_isEditing)
                  TextButton(
                    key: const ValueKey('memory-delete'),
                    onPressed: _saving
                        ? null
                        : () =>
                              Navigator.of(context)
                                  .pop(MemoryDeleteRequested(memory!)),
                    style: TextButton.styleFrom(
                      foregroundColor: colors.crimson700,
                      minimumSize: Size(0, tokens.sizing.buttonHeight),
                    ),
                    child: Text(l10n.memoryDelete),
                  )
                else
                  const SizedBox.shrink(),
                Wrap(
                  spacing: space.space2,
                  children: [
                    TextButton(
                      onPressed: _saving
                          ? null
                          : () => Navigator.of(context).pop(),
                      style: TextButton.styleFrom(
                        minimumSize: Size(0, tokens.sizing.buttonHeight),
                      ),
                      child: Text(l10n.memoryCancel),
                    ),
                    FilledButton(
                      key: const ValueKey('memory-save'),
                      onPressed: canSave ? _save : null,
                      child: _saving
                          ? SizedBox(
                              width: tokens.sizing.iconSm,
                              height: tokens.sizing.iconSm,
                              child: const CircularProgressIndicator(
                                strokeWidth: 2,
                              ),
                            )
                          : Text(
                              confirm && _content.text == memory!.content
                                  ? l10n.memoryConfirm
                                  : l10n.memorySave,
                            ),
                    ),
                  ],
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _save() async {
    if (_saving) {
      return;
    }
    final content = _content.text.trim();
    if (content.isEmpty || _content.text.characters.length > _maxLength) {
      return;
    }
    setState(() {
      _saving = true;
      _failure = null;
    });
    final controller = ref.read(memoryControllerProvider.notifier);
    final memory = widget.memory;
    final result = memory == null
        ? await controller.create(kind: _kind, content: content)
        : await controller.correct(
            memory,
            content: content,
            confirm: memory.status == 'proposed',
          );
    if (!mounted) {
      return;
    }
    if (result.status == MemoryWriteStatus.success) {
      Navigator.of(context).pop(const MemorySaved());
      return;
    }
    setState(() {
      _saving = false;
      _failure = result.failure;
    });
  }
}

class _SourceRow extends StatelessWidget {
  const _SourceRow({required this.memory, required this.onOpen});

  final ShadowMemory memory;
  final ValueChanged<String> onOpen;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final threadId = memory.sourceThreadId;

    if (!hasMemorySource(memory) || threadId == null) {
      return Text(
        l10n.memorySourceRemoved,
        style: tokens.typography.caption.copyWith(color: colors.textSecondary),
      );
    }

    return Wrap(
      crossAxisAlignment: WrapCrossAlignment.center,
      spacing: space.space2,
      runSpacing: space.space1,
      children: [
        Text(
          l10n.memorySource,
          style: tokens.typography.caption.copyWith(
            color: colors.textSecondary,
          ),
        ),
        TextButton(
          onPressed: () => onOpen(threadId),
          style: TextButton.styleFrom(
            minimumSize: Size(0, tokens.sizing.buttonHeight),
          ),
          child: Text(l10n.memorySourceOpen),
        ),
      ],
    );
  }
}
