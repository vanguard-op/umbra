import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../controllers/memory_controller.dart';
import '../../data/memory_format.dart';
import '../../data/memory_models.dart';
import 'memory_delete_dialog.dart';

/// The outcome the Screen 17 sheet returns to the list.
enum MemoryEditorResult { saved, deleted }

/// The Screen 17 add and edit sheet (FEAT-002, C-001).
///
/// The sheet owns only the statement being typed; [MemoryController] owns the
/// write. A statement above 500 characters shows its count and keeps Save
/// disabled (Screen 17 Long content).
abstract final class MemoryEditorSheet {
  static Future<MemoryEditorResult?> show(
    BuildContext context, {
    ShadowMemory? memory,
  }) {
    final l10n = AppLocalizations.of(context);
    return UmbraSheet.show<MemoryEditorResult>(
      context,
      title: memory == null ? l10n.memoryAddTitle : l10n.memoryEditTitle,
      child: _MemoryEditorBody(memory: memory),
    );
  }
}

class _MemoryEditorBody extends ConsumerStatefulWidget {
  const _MemoryEditorBody({this.memory});

  final ShadowMemory? memory;

  @override
  ConsumerState<_MemoryEditorBody> createState() => _MemoryEditorBodyState();
}

class _MemoryEditorBodyState extends ConsumerState<_MemoryEditorBody> {
  late final TextEditingController _contentController;
  late String _kind;
  bool _submitting = false;
  bool _deleting = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _contentController = TextEditingController(
      text: widget.memory?.content ?? '',
    );
    _kind = widget.memory?.kind ?? memoryKinds.first;
  }

  @override
  void dispose() {
    _contentController.dispose();
    super.dispose();
  }

  bool get _tooLong => _contentController.text.characters.length > 500;

  bool get _canSave {
    final text = _contentController.text.trim();
    return text.isNotEmpty && !_tooLong && !_submitting && !_deleting;
  }

  Future<void> _save() async {
    if (!_canSave) {
      return;
    }
    final l10n = AppLocalizations.of(context);
    final text = _contentController.text.trim();
    final controller = ref.read(memoryControllerProvider.notifier);
    setState(() {
      _submitting = true;
      _error = null;
    });

    final memory = widget.memory;
    final result = memory == null
        ? await controller.create(kind: _kind, content: text)
        : await controller.correct(
            memory,
            content: text,
            confirm: memory.status == 'proposed',
          );

    if (!mounted) {
      return;
    }
    if (result.status == MemoryWriteStatus.success) {
      Navigator.of(context).pop(MemoryEditorResult.saved);
      return;
    }
    setState(() {
      _submitting = false;
      _error = l10n.memorySaveError;
    });
  }

  Future<void> _delete() async {
    final memory = widget.memory;
    if (memory == null || _submitting || _deleting) {
      return;
    }
    final l10n = AppLocalizations.of(context);
    final confirmed = await MemoryDeleteDialog.show(context);
    if (confirmed != true || !mounted) {
      return;
    }

    setState(() {
      _deleting = true;
      _error = null;
    });
    final result = await ref
        .read(memoryControllerProvider.notifier)
        .delete(memory);

    if (!mounted) {
      return;
    }
    if (result.status == MemoryWriteStatus.success) {
      Navigator.of(context).pop(MemoryEditorResult.deleted);
      return;
    }
    setState(() {
      _deleting = false;
      _error = l10n.memoryDeleteError;
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final memory = widget.memory;
    final length = _contentController.text.characters.length;
    final statusLabel = memory == null
        ? null
        : memoryStatusLabel(l10n, memory.status);

    return SingleChildScrollView(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (memory == null) ...[
            Text(
              l10n.memoryKindLabel,
              style: type.label.copyWith(color: colors.textSecondary),
            ),
            SizedBox(height: spacing.space3),
            Wrap(
              spacing: spacing.space2,
              runSpacing: spacing.space2,
              children: [
                for (final kind in memoryKinds)
                  _KindPill(
                    label: memoryKindLabel(l10n, kind),
                    selected: _kind == kind,
                    onTap: () => setState(() => _kind = kind),
                  ),
              ],
            ),
            SizedBox(height: spacing.space4),
          ] else ...[
            Wrap(
              spacing: spacing.space2,
              runSpacing: spacing.space1,
              children: [
                UmbraBadge(label: memoryKindLabel(l10n, memory.kind)),
                if (statusLabel != null)
                  UmbraBadge(
                    label: statusLabel,
                    tone: memory.status == 'proposed'
                        ? UmbraBadgeTone.warning
                        : UmbraBadgeTone.info,
                  ),
              ],
            ),
            if (memory.status == 'proposed') ...[
              SizedBox(height: spacing.space2),
              Text(
                l10n.memoryProposedNote,
                style: type.caption.copyWith(color: colors.textSecondary),
              ),
            ],
            SizedBox(height: spacing.space4),
          ],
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
          if (_error != null) ...[
            SizedBox(height: spacing.space3),
            UmbraInlineNotice(
              message: _error!,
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
              if (memory != null)
                TextButton(
                  onPressed: _submitting || _deleting ? null : _delete,
                  style: TextButton.styleFrom(
                    foregroundColor: colors.crimson700,
                  ),
                  child: Text(l10n.memoryDelete),
                ),
              UmbraButton(
                label: l10n.memoryCancel,
                variant: UmbraButtonVariant.ghost,
                onPressed: _submitting || _deleting
                    ? null
                    : () => Navigator.of(context).pop(),
              ),
              UmbraButton(
                label: memory?.status == 'proposed'
                    ? l10n.memoryConfirm
                    : l10n.memorySave,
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

class _KindPill extends StatelessWidget {
  const _KindPill({
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final radius = BorderRadius.circular(UmbraRadii.full);

    return Semantics(
      button: true,
      selected: selected,
      label: label,
      child: ExcludeSemantics(
        child: Material(
          type: MaterialType.transparency,
          child: InkWell(
            onTap: onTap,
            borderRadius: radius,
            focusColor: colors.dusk100,
            child: ConstrainedBox(
              constraints: BoxConstraints(minHeight: sizing.buttonHeight),
              child: DecoratedBox(
                decoration: BoxDecoration(
                  color: selected ? colors.dusk100 : colors.surface,
                  borderRadius: radius,
                  border: Border.all(
                    color: selected ? colors.dusk300 : colors.border,
                  ),
                ),
                child: Padding(
                  padding: EdgeInsets.symmetric(
                    horizontal: spacing.space4,
                    vertical: spacing.space2,
                  ),
                  child: Center(
                    widthFactor: 1,
                    child: Text(
                      label,
                      style: type.label.copyWith(
                        color: selected ? colors.dusk700 : colors.textSecondary,
                      ),
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
