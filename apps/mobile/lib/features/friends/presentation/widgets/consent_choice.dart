import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/friends_format.dart';

/// The three scopes a friend request can grant (Screen 10, FEAT-003).
const List<String> consentScopes = ['one_time', 'persistent', 'none'];

/// The consent choice that owns Screen 10.
///
/// One-time consent is the common case and is selected by default by the
/// screen; the choice only reports an intent and never writes.
class ConsentChoice extends StatelessWidget {
  const ConsentChoice({
    super.key,
    required this.selected,
    required this.onChanged,
    this.enabled = true,
    this.scopes = consentScopes,
    this.descriptionFor,
  });

  final String selected;
  final ValueChanged<String> onChanged;
  final bool enabled;

  /// The order the choices render in; Screen 9 lists none first because it is
  /// the option that closes open conversations.
  final List<String> scopes;

  /// An optional description override for a scope whose consequence differs
  /// on the screen using the choice (Screen 9 Consent scope sheet).
  final String Function(AppLocalizations l10n, String scope)? descriptionFor;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          l10n.requestsConsentLegend,
          style: type.label.copyWith(color: colors.textSecondary),
        ),
        SizedBox(height: spacing.space3),
        for (var index = 0; index < scopes.length; index++) ...[
          if (index > 0) SizedBox(height: spacing.space2),
          _ConsentOptionTile(
            value: scopes[index],
            description: descriptionFor?.call(l10n, scopes[index]),
            selected: selected == scopes[index],
            enabled: enabled,
            onSelected: () => onChanged(scopes[index]),
          ),
        ],
      ],
    );
  }
}

class _ConsentOptionTile extends StatefulWidget {
  const _ConsentOptionTile({
    required this.value,
    required this.selected,
    required this.enabled,
    required this.onSelected,
    this.description,
  });

  final String value;
  final String? description;
  final bool selected;
  final bool enabled;
  final VoidCallback onSelected;

  @override
  State<_ConsentOptionTile> createState() => _ConsentOptionTileState();
}

class _ConsentOptionTileState extends State<_ConsentOptionTile> {
  bool _focused = false;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final focus = context.umbra.focus;
    final duration = UmbraMotion.resolve(context, UmbraMotion.fast);
    final curve = UmbraMotion.curveFor(context);

    final selected = widget.selected;
    final enabled = widget.enabled;
    final background = selected ? colors.dusk100 : colors.surface;
    final border = _focused
        ? Border.all(color: focus.color, width: focus.width)
        : Border.all(
            color: !enabled
                ? colors.ink300
                : selected
                ? colors.dusk300
                : colors.border,
          );
    final labelColor = enabled ? colors.textPrimary : colors.ink300;
    final bodyColor = enabled ? colors.textSecondary : colors.ink300;

    return MergeSemantics(
      child: Semantics(
        button: true,
        enabled: enabled,
        checked: selected,
        inMutuallyExclusiveGroup: true,
        child: FocusableActionDetector(
          enabled: enabled,
          mouseCursor: enabled
              ? SystemMouseCursors.click
              : SystemMouseCursors.basic,
          onShowFocusHighlight: (value) {
            if (_focused != value) {
              setState(() => _focused = value);
            }
          },
          actions: <Type, Action<Intent>>{
            ActivateIntent: CallbackAction<ActivateIntent>(
              onInvoke: (intent) {
                if (enabled) {
                  widget.onSelected();
                }
                return null;
              },
            ),
          },
          child: AnimatedContainer(
            duration: duration,
            curve: curve,
            decoration: BoxDecoration(
              color: background,
              borderRadius: BorderRadius.circular(UmbraRadii.md),
              border: border,
            ),
            child: Material(
              type: MaterialType.transparency,
              child: InkWell(
                onTap: enabled ? widget.onSelected : null,
                canRequestFocus: false,
                borderRadius: BorderRadius.circular(UmbraRadii.md),
                child: ConstrainedBox(
                  constraints: BoxConstraints(minHeight: sizing.inputHeight),
                  child: Padding(
                    padding: EdgeInsets.all(spacing.space3),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        _RadioMark(selected: selected, enabled: enabled),
                        SizedBox(width: spacing.space3),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                consentChoiceLabel(l10n, widget.value),
                                style: type.bodyLg.copyWith(color: labelColor),
                              ),
                              SizedBox(height: spacing.space1),
                              Text(
                                widget.description ??
                                    consentChoiceDescription(
                                      l10n,
                                      widget.value,
                                    ),
                                style: type.body.copyWith(color: bodyColor),
                              ),
                            ],
                          ),
                        ),
                      ],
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

class _RadioMark extends StatelessWidget {
  const _RadioMark({required this.selected, required this.enabled});

  final bool selected;
  final bool enabled;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final focus = context.umbra.focus;

    final ringColor = !enabled
        ? colors.ink300
        : selected
        ? colors.dusk700
        : colors.ink300;
    final ring = selected
        ? Border.all(color: ringColor, width: focus.width)
        : Border.all(color: ringColor);

    return Container(
      width: sizing.iconMd,
      height: sizing.iconMd,
      alignment: Alignment.center,
      decoration: BoxDecoration(shape: BoxShape.circle, border: ring),
      child: selected
          ? SizedBox(
              width: spacing.space2,
              height: spacing.space2,
              child: DecoratedBox(
                decoration: BoxDecoration(
                  color: enabled ? colors.dusk700 : colors.ink300,
                  shape: BoxShape.circle,
                ),
              ),
            )
          : null,
    );
  }
}

/// Opens the consent disclosure sheet (Screen 10 overlay).
///
/// The sheet explains what the friend's shadow may ask, what it will not do,
/// and how to stop it; the screen owns dismissal through the same navigator.
Future<void> showConsentDetailsSheet(BuildContext context) {
  final l10n = AppLocalizations.of(context);
  final colors = context.umbraColors;
  final spacing = context.umbraSpace;
  final type = context.umbraType;

  return UmbraSheet.show<void>(
    context,
    title: l10n.consentDetailsTitle,
    child: Flexible(
      child: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              l10n.consentDetailsIntro,
              style: type.body.copyWith(color: colors.textSecondary),
            ),
            SizedBox(height: spacing.space5),
            _DetailsHeading(text: l10n.consentDetailsAllowedHeading),
            SizedBox(height: spacing.space2),
            _DetailsBullet(text: l10n.consentDetailsAllowedPlans),
            _DetailsBullet(text: l10n.consentDetailsAllowedPreferences),
            _DetailsBullet(text: l10n.consentDetailsAllowedUpdates),
            SizedBox(height: spacing.space5),
            _DetailsHeading(text: l10n.consentDetailsLimitsHeading),
            SizedBox(height: spacing.space2),
            Text(
              l10n.consentDetailsLimits,
              style: type.body.copyWith(color: colors.textSecondary),
            ),
            SizedBox(height: spacing.space5),
            _DetailsHeading(text: l10n.consentDetailsStopHeading),
            SizedBox(height: spacing.space2),
            Text(
              l10n.consentDetailsStop,
              style: type.body.copyWith(color: colors.textSecondary),
            ),
          ],
        ),
      ),
    ),
    actions: [
      Builder(
        builder: (sheetContext) => UmbraButton(
          label: l10n.consentDetailsClose,
          variant: UmbraButtonVariant.secondary,
          onPressed: () => Navigator.of(sheetContext).pop(),
        ),
      ),
    ],
  );
}

class _DetailsHeading extends StatelessWidget {
  const _DetailsHeading({required this.text});

  final String text;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final type = context.umbraType;

    return Text(text, style: type.heading2.copyWith(color: colors.textPrimary));
  }
}

class _DetailsBullet extends StatelessWidget {
  const _DetailsBullet({required this.text});

  final String text;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    return Padding(
      padding: EdgeInsets.only(bottom: spacing.space2),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.check_rounded, size: sizing.iconSm, color: colors.dusk700),
          SizedBox(width: spacing.space2),
          Expanded(
            child: Text(
              text,
              style: type.body.copyWith(color: colors.textSecondary),
            ),
          ),
        ],
      ),
    );
  }
}
