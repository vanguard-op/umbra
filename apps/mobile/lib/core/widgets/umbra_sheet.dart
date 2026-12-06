import 'package:flutter/material.dart';

import '../../app/theme/umbra_theme.dart';

/// A modal sheet body with an optional title, supporting line, and action row.
///
/// The sheet surface, radius, and drag handle come from the theme; this widget
/// only composes the content so a screen keeps its own state and dismisses
/// from the scope that opened it.
class UmbraSheet extends StatelessWidget {
  const UmbraSheet({
    super.key,
    this.title,
    this.subtitle,
    required this.child,
    this.actions = const <Widget>[],
  });

  final String? title;
  final String? subtitle;
  final Widget child;
  final List<Widget> actions;

  /// Shows [child] in a themed modal sheet and returns its result.
  static Future<T?> show<T>(
    BuildContext context, {
    required Widget child,
    String? title,
    String? subtitle,
    List<Widget> actions = const <Widget>[],
    bool isScrollControlled = true,
  }) {
    return showModalBottomSheet<T>(
      context: context,
      isScrollControlled: isScrollControlled,
      useSafeArea: true,
      showDragHandle: true,
      builder: (context) => UmbraSheet(
        title: title,
        subtitle: subtitle,
        actions: actions,
        child: child,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final keyboardInset = MediaQuery.viewInsetsOf(context).bottom;

    return Padding(
      padding: EdgeInsets.fromLTRB(
        spacing.space5,
        spacing.space2,
        spacing.space5,
        spacing.space5 + keyboardInset,
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (title != null)
            Text(
              title!,
              style: type.heading2.copyWith(color: colors.textPrimary),
            ),
          if (subtitle != null) ...[
            SizedBox(height: spacing.space1),
            Text(
              subtitle!,
              style: type.body.copyWith(color: colors.textSecondary),
            ),
          ],
          if (title != null || subtitle != null)
            SizedBox(height: spacing.space4),
          child,
          if (actions.isNotEmpty) ...[
            SizedBox(height: spacing.space5),
            Wrap(
              alignment: WrapAlignment.end,
              spacing: spacing.space3,
              runSpacing: spacing.space2,
              children: actions,
            ),
          ],
        ],
      ),
    );
  }
}
