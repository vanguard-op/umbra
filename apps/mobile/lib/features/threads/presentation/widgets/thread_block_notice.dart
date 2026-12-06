import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import 'thread_notices.dart';

/// The Screen 8 block notices (FEAT-010).
///
/// A block the viewer placed names the other person and offers Unblock; a block
/// placed on the viewer says only that contact is unavailable, with no block
/// label. Both leave the thread read-only.
class ThreadBlockNotice extends StatefulWidget {
  const ThreadBlockNotice({
    super.key,
    required this.name,
    required this.unavailable,
    required this.onUnblock,
  });

  final String name;

  /// True when the other person blocked the viewer (Screen 8 Unavailable).
  final bool unavailable;

  /// Returns true when the unblock saved.
  final Future<bool> Function() onUnblock;

  @override
  State<ThreadBlockNotice> createState() => _ThreadBlockNoticeState();
}

class _ThreadBlockNoticeState extends State<ThreadBlockNotice> {
  bool _busy = false;
  bool _failed = false;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);

    if (widget.unavailable) {
      return ThreadBanner(
        title: l10n.threadUnavailableTitle,
        body: l10n.threadUnavailableBody,
        tone: UmbraNoticeTone.neutral,
        icon: Icons.link_off,
        liveRegion: true,
      );
    }

    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    return Semantics(
      container: true,
      liveRegion: true,
      child: DecoratedBox(
        decoration: BoxDecoration(
          color: colors.crimson100,
          borderRadius: BorderRadius.circular(UmbraRadii.md),
          border: Border.all(color: colors.crimson300),
        ),
        child: Padding(
          padding: EdgeInsets.all(spacing.space4),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(
                    Icons.block_outlined,
                    size: sizing.iconMd,
                    color: colors.crimson700,
                  ),
                  SizedBox(width: spacing.space3),
                  Expanded(
                    child: Text(
                      l10n.threadBlockedTitle(widget.name),
                      style: type.label.copyWith(color: colors.crimson700),
                    ),
                  ),
                ],
              ),
              SizedBox(height: spacing.space1),
              Text(
                l10n.threadBlockedBody,
                style: type.body.copyWith(color: colors.textPrimary),
              ),
              if (_failed) ...[
                SizedBox(height: spacing.space2),
                Text(
                  l10n.threadUnblockError,
                  style: type.caption.copyWith(color: colors.crimson700),
                ),
              ],
              SizedBox(height: spacing.space2),
              UmbraButton(
                label: _busy ? l10n.threadUnblocking : l10n.threadUnblock,
                variant: UmbraButtonVariant.secondary,
                loading: _busy,
                onPressed: _busy ? null : _unblock,
              ),
            ],
          ),
        ),
      ),
    );
  }

  Future<void> _unblock() async {
    setState(() {
      _busy = true;
      _failed = false;
    });
    final saved = await widget.onUnblock();
    if (!mounted) {
      return;
    }
    setState(() {
      _busy = false;
      _failed = !saved;
    });
  }
}
