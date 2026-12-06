import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/memory_models.dart';

/// One memory in the Screen 17 list.
///
/// The statement is the row; its kind, status, and update time recede. A
/// memory whose source thread is gone keeps its statement and shows no link
/// (FEAT-002, Screen 17 Source removed).
class MemoryRow extends StatelessWidget {
  const MemoryRow({
    super.key,
    required this.memory,
    required this.kindLabel,
    required this.updatedLabel,
    this.statusLabel,
    this.onOpen,
    this.onOpenSource,
  });

  final ShadowMemory memory;
  final String kindLabel;
  final String updatedLabel;
  final String? statusLabel;
  final VoidCallback? onOpen;
  final VoidCallback? onOpenSource;

  bool get _hasSource =>
      memory.sourceThreadId != null && memory.sourceThreadId!.isNotEmpty;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    final statusTone = switch (memory.status) {
      'proposed' => UmbraBadgeTone.warning,
      'corrected' => UmbraBadgeTone.info,
      _ => UmbraBadgeTone.neutral,
    };

    final semanticLabel = [
      l10n.memoryRowOpen(kindLabel),
      memory.content,
      ?statusLabel,
      updatedLabel,
      _hasSource ? l10n.memorySource : l10n.memorySourceRemoved,
    ].join('. ');

    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Semantics(
          button: onOpen != null,
          enabled: onOpen != null,
          label: semanticLabel,
          child: ExcludeSemantics(
            child: Material(
              type: MaterialType.transparency,
              child: InkWell(
                onTap: onOpen,
                borderRadius: BorderRadius.circular(UmbraRadii.md),
                child: Padding(
                  padding: EdgeInsets.symmetric(
                    horizontal: spacing.space3,
                    vertical: spacing.space4,
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Expanded(
                            child: Wrap(
                              spacing: spacing.space2,
                              runSpacing: spacing.space1,
                              children: [
                                UmbraBadge(label: kindLabel),
                                if (statusLabel != null)
                                  UmbraBadge(
                                    label: statusLabel!,
                                    tone: statusTone,
                                    icon: memory.status == 'proposed'
                                        ? Icons.hourglass_empty
                                        : Icons.edit_outlined,
                                  ),
                              ],
                            ),
                          ),
                          SizedBox(width: spacing.space2),
                          Flexible(
                            child: Text(
                              updatedLabel,
                              textAlign: TextAlign.end,
                              style: type.caption.copyWith(
                                color: colors.textSecondary,
                              ),
                            ),
                          ),
                        ],
                      ),
                      SizedBox(height: spacing.space2),
                      Text(
                        memory.content,
                        style: type.bodyLg.copyWith(color: colors.textPrimary),
                      ),
                      SizedBox(height: spacing.space2),
                      Row(
                        children: [
                          Icon(
                            _hasSource
                                ? Icons.forum_outlined
                                : Icons.link_off_outlined,
                            size: sizing.iconSm,
                            color: colors.textSecondary,
                          ),
                          SizedBox(width: spacing.space1),
                          Expanded(
                            child: Text(
                              _hasSource
                                  ? l10n.memorySource
                                  : l10n.memorySourceRemoved,
                              style: type.caption.copyWith(
                                color: colors.textSecondary,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
        if (_hasSource && onOpenSource != null)
          Align(
            alignment: Alignment.centerLeft,
            child: Padding(
              padding: EdgeInsets.only(left: spacing.space3),
              child: TextButton(
                onPressed: onOpenSource,
                style: TextButton.styleFrom(foregroundColor: colors.dusk700),
                child: Text(l10n.memorySourceOpen),
              ),
            ),
          ),
        Divider(height: spacing.space1, color: colors.border),
      ],
    );
  }
}
