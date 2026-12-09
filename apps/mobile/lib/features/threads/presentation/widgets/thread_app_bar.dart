import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';

/// Screen 8's app bar, whose identity block opens the shadow profile
/// (Screen 8 App bar; FEAT-009).
///
/// It mirrors [UmbraAppBar]'s chrome, but the title is a real control: the
/// screen document makes the header the profile's entry point, and a plain
/// title cannot carry that interaction or announce it to a screen reader.
class ThreadAppBar extends StatelessWidget implements PreferredSizeWidget {
  const ThreadAppBar({
    super.key,
    required this.title,
    this.showBack = true,
    this.backTooltip,
    this.onOpenProfile,
    this.actions = const <Widget>[],
  });

  /// The identity control's test and focus key.
  static const identityKey = Key('thread-identity');

  final String title;
  final bool showBack;
  final String? backTooltip;

  /// Opens the shadow profile; null while the thread has no data yet.
  final VoidCallback? onOpenProfile;
  final List<Widget> actions;

  double get _toolbarHeight => UmbraSizing.mobile.buttonHeight;

  @override
  Size get preferredSize => Size.fromHeight(_toolbarHeight);

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final l10n = AppLocalizations.of(context);

    final router = GoRouter.maybeOf(context);
    final canPop = router?.canPop() ?? false;
    final leading = showBack && router != null && canPop
        ? IconButton(
            tooltip: backTooltip ?? l10n.backLabel,
            icon: const BackButtonIcon(),
            onPressed: () => router.pop(),
          )
        : null;

    final identity = _Identity(
      title: title,
      onTap: onOpenProfile,
      agentLabel: l10n.threadAgentBadge,
      openLabel: l10n.threadProfileOpen(title),
    );

    return AppBar(
      toolbarHeight: _toolbarHeight,
      automaticallyImplyLeading: false,
      leading: leading,
      titleSpacing: leading == null ? spacing.space4 : spacing.space2,
      backgroundColor: colors.surface,
      surfaceTintColor: colors.surface,
      elevation: 0,
      scrolledUnderElevation: 0,
      title: identity,
      actions: actions,
    );
  }
}

class _Identity extends StatelessWidget {
  const _Identity({
    required this.title,
    required this.onTap,
    required this.agentLabel,
    required this.openLabel,
  });

  final String title;
  final VoidCallback? onTap;
  final String agentLabel;
  final String openLabel;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    final content = Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Flexible(
          child: Text(
            title,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: type.heading2.copyWith(color: colors.textPrimary),
          ),
        ),
        // The badge belongs to loaded thread data; loading and error keep a
        // plain title rather than labelling an unknown conversation.
        if (onTap != null) ...[
          SizedBox(width: spacing.space2),
          UmbraBadge(
            label: agentLabel,
            tone: UmbraBadgeTone.info,
            icon: Icons.smart_toy_outlined,
          ),
        ],
      ],
    );

    if (onTap == null) {
      return content;
    }

    // The title and the agent badge are one control, so tapping the header
    // anywhere on the identity line opens the profile.
    return Semantics(
      container: true,
      button: true,
      label: openLabel,
      child: Material(
        type: MaterialType.transparency,
        child: InkWell(
          key: ThreadAppBar.identityKey,
          onTap: onTap,
          borderRadius: BorderRadius.circular(UmbraRadii.sm),
          child: ConstrainedBox(
            constraints: BoxConstraints(
              minHeight: UmbraSizing.mobile.buttonHeight,
            ),
            child: Padding(
              padding: EdgeInsets.symmetric(
                vertical: spacing.space2,
                horizontal: spacing.space1,
              ),
              child: Align(
                alignment: Alignment.centerLeft,
                child: ExcludeSemantics(child: content),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
