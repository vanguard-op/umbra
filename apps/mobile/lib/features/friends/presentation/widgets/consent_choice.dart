import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/friends_format.dart';

/// One selectable consent scope on Screen 10, with one-time consent first and
/// selected by default (R-003, Screen 10 Visual Focus).
class ConsentChoiceField extends StatelessWidget {
  const ConsentChoiceField({
    super.key,
    required this.value,
    required this.onChanged,
    required this.legend,
    this.disabled = false,
  });

  final String value;
  final ValueChanged<String> onChanged;
  final String legend;
  final bool disabled;

  static const options = <String>['one_time', 'persistent', 'none'];

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          legend,
          style: tokens.typography.label.copyWith(color: colors.textPrimary),
        ),
        SizedBox(height: tokens.spacing.space2),
        RadioGroup<String>(
          groupValue: value,
          onChanged: (next) {
            if (!disabled && next != null) {
              onChanged(next);
            }
          },
          child: Column(
            children: [
              for (final option in options) ...[
                _ConsentOption(
                  value: option,
                  selected: value == option,
                  enabled: !disabled,
                  label: consentChoiceLabel(l10n, option),
                  description: consentChoiceDescription(l10n, option),
                ),
                if (option != options.last)
                  SizedBox(height: tokens.spacing.space2),
              ],
            ],
          ),
        ),
      ],
    );
  }
}

class _ConsentOption extends StatelessWidget {
  const _ConsentOption({
    required this.value,
    required this.selected,
    required this.enabled,
    required this.label,
    required this.description,
  });

  final String value;
  final bool selected;
  final bool enabled;
  final String label;
  final String description;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;

    return RadioListTile<String>(
      value: value,
      enabled: enabled,
      selected: selected,
      tileColor: colors.surface,
      selectedTileColor: colors.dusk100,
      contentPadding: EdgeInsets.symmetric(
        horizontal: tokens.spacing.space3,
        vertical: tokens.spacing.space2,
      ),
      materialTapTargetSize: MaterialTapTargetSize.padded,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(UmbraRadii.md),
        side: BorderSide(color: selected ? colors.dusk500 : colors.border),
      ),
      controlAffinity: ListTileControlAffinity.leading,
      title: Text(
        label,
        style: tokens.typography.label.copyWith(
          color: colors.textPrimary,
          fontWeight: FontWeight.w600,
        ),
      ),
      subtitle: Text(
        description,
        style: tokens.typography.caption.copyWith(color: colors.textSecondary),
      ),
    );
  }
}
