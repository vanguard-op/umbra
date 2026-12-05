import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';

/// The tone a Screen 8 notice uses. Colour never carries the meaning alone:
/// every notice also carries an icon and a title.
enum ThreadNoticeTone { info, warning, danger, success }

class ThreadNoticeCard extends StatelessWidget {
  const ThreadNoticeCard({
    super.key,
    required this.title,
    required this.tone,
    this.body,
    this.action,
  });

  final String title;
  final String? body;
  final ThreadNoticeTone tone;
  final Widget? action;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final inset = space.space4;
    final type = tokens.typography;

    final (background, border, foreground, icon) = switch (tone) {
      ThreadNoticeTone.info => (
        colors.dusk100,
        colors.dusk300,
        colors.dusk900,
        Icons.info_outline,
      ),
      ThreadNoticeTone.warning => (
        colors.amber100,
        colors.amber300,
        colors.amber900,
        Icons.error_outline,
      ),
      ThreadNoticeTone.danger => (
        colors.crimson100,
        colors.crimson300,
        colors.crimson900,
        Icons.warning_amber_outlined,
      ),
      ThreadNoticeTone.success => (
        colors.sage100,
        colors.sage300,
        colors.sage900,
        Icons.check_circle_outline,
      ),
    };

    return Semantics(
      container: true,
      liveRegion: tone != ThreadNoticeTone.info,
      child: Container(
        width: double.infinity,
        padding: EdgeInsets.all(inset),
        decoration: BoxDecoration(
          color: background,
          borderRadius: BorderRadius.circular(UmbraRadii.md),
          border: Border.all(color: border),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(icon, size: tokens.sizing.iconMd, color: foreground),
                SizedBox(width: space.space3),
                Expanded(
                  child: Semantics(
                    header: true,
                    child: Text(
                      title,
                      style: type.label.copyWith(
                        color: foreground,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                ),
              ],
            ),
            if (body != null) ...[
              SizedBox(height: space.space2),
              Padding(
                padding: EdgeInsets.only(
                  left: tokens.sizing.iconMd + space.space3,
                ),
                child: Text(
                  body!,
                  style: type.body.copyWith(color: foreground),
                ),
              ),
            ],
            if (action != null) ...[
              SizedBox(height: space.space2),
              Padding(
                padding: EdgeInsets.only(
                  left: tokens.sizing.iconMd + space.space3,
                ),
                child: action,
              ),
            ],
          ],
        ),
      ),
    );
  }
}

/// The disclosure banner that states shadows are speaking and who they
/// represent (Screen 8; FEAT-009).
class ThreadDisclosureBanner extends StatelessWidget {
  const ThreadDisclosureBanner({
    super.key,
    required this.title,
    required this.body,
  });

  final String title;
  final String body;

  @override
  Widget build(BuildContext context) {
    return ThreadNoticeCard(
      title: title,
      body: body,
      tone: ThreadNoticeTone.info,
    );
  }
}

/// Crisis resources for a self-harm hold (FEAT-011). The local emergency and
/// published hotline text are always present so a failed link still leaves the
/// reader with the number (Screen 8 Crisis resources Unavailable).
class ThreadCrisisResources extends StatelessWidget {
  const ThreadCrisisResources({
    super.key,
    required this.onOpenResource,
    this.linkFailed = false,
  });

  final VoidCallback onOpenResource;
  final bool linkFailed;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final type = tokens.typography;

    return ThreadNoticeCard(
      title: l10n.threadCrisisTitle,
      tone: ThreadNoticeTone.danger,
      body: l10n.threadCrisisBody,
      action: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            l10n.threadCrisisHotline,
            style: type.body.copyWith(color: colors.crimson900),
          ),
          SizedBox(height: space.space2),
          Text(
            l10n.threadCrisisFallback,
            style: type.body.copyWith(color: colors.crimson900),
          ),
          SizedBox(height: space.space1),
          TextButton(
            onPressed: onOpenResource,
            style: TextButton.styleFrom(
              foregroundColor: colors.crimson900,
              padding: EdgeInsets.symmetric(
                horizontal: space.space2,
                vertical: space.space2,
              ),
              minimumSize: Size(0, tokens.sizing.buttonHeight),
            ),
            child: Text(l10n.threadCrisisLink),
          ),
          if (linkFailed)
            Text(
              l10n.threadCrisisLinkFailed,
              style: type.caption.copyWith(color: colors.crimson900),
            ),
        ],
      ),
    );
  }
}
