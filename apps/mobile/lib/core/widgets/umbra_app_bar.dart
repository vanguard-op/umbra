import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../app/theme/umbra_theme.dart';
import '../../l10n/app_localizations.dart';
import '../../theme/generated/umbra_tokens.dart';

/// A token-bound app bar with an optional supporting line.
///
/// The back action appears only when the router can actually pop, and it is
/// labelled from `AppLocalizations`. `preferredSize` is computed before a
/// context exists, so it uses the generated base sizing values; the toolbar
/// height is pinned to the same values to keep the reservation and the render
/// in step.
class UmbraAppBar extends StatelessWidget implements PreferredSizeWidget {
  const UmbraAppBar({
    super.key,
    required this.title,
    this.subtitle,
    this.showBack,
    this.leading,
    this.actions = const <Widget>[],
    this.backTooltip,
    this.centerTitle = false,
  });

  final String title;
  final String? subtitle;
  final bool? showBack;
  final Widget? leading;
  final List<Widget> actions;
  final String? backTooltip;
  final bool centerTitle;

  double get _toolbarHeight => subtitle == null
      ? UmbraSizing.mobile.buttonHeight
      : UmbraSizing.mobile.inputHeight + UmbraSpacing.mobile.space2;

  @override
  Size get preferredSize => Size.fromHeight(_toolbarHeight);

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final l10n = AppLocalizations.of(context);

    final router = GoRouter.maybeOf(context);
    final canPop = router?.canPop() ?? false;
    final resolvedShowBack = showBack ?? canPop;

    final backAction = resolvedShowBack && router != null
        ? IconButton(
            tooltip: backTooltip ?? l10n.backLabel,
            icon: const BackButtonIcon(),
            onPressed: () => router.pop(),
          )
        : null;
    final resolvedLeading = leading ?? backAction;

    return AppBar(
      toolbarHeight: _toolbarHeight,
      automaticallyImplyLeading: false,
      leading: resolvedLeading,
      titleSpacing: resolvedLeading == null ? spacing.space4 : spacing.space2,
      centerTitle: centerTitle,
      backgroundColor: colors.surface,
      surfaceTintColor: colors.surface,
      elevation: 0,
      scrolledUnderElevation: 0,
      title: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            title,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: type.heading2.copyWith(color: colors.textPrimary),
          ),
          if (subtitle != null)
            Text(
              subtitle!,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: type.body.copyWith(color: colors.textSecondary),
            ),
        ],
      ),
      actions: actions,
    );
  }
}
