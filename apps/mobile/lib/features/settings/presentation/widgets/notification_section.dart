import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/settings_format.dart';
import '../../data/settings_models.dart';
import 'settings_choice_pill.dart';

/// The Screen 18 notification section: the digest hour, the delivery channels,
/// and the quiet-hours window (FEAT-012, NotificationPreference).
///
/// It is one of the screen's two visual focuses, so it carries the same
/// heading weight and surface as the profile block. Each declared state is
/// rendered here: loading, missing (defaults), error, invalid, saving, saved,
/// and failure.
class NotificationSection extends StatelessWidget {
  const NotificationSection({
    super.key,
    required this.preference,
    required this.missing,
    required this.loading,
    required this.failed,
    required this.offline,
    required this.saving,
    required this.saved,
    required this.saveFailed,
    required this.digestHour,
    required this.channels,
    required this.quietStart,
    required this.quietEnd,
    required this.timeZoneLabel,
    required this.onDigestHourChanged,
    required this.onChannelsChanged,
    required this.onQuietChanged,
    required this.onSave,
    required this.onRetry,
    this.embedded = false,
  });

  final NotificationPreference? preference;
  final bool missing;
  final bool loading;
  final bool failed;
  final bool offline;
  final bool saving;
  final bool saved;
  final bool saveFailed;
  final int digestHour;
  final String channels;
  final TextEditingController quietStart;
  final TextEditingController quietEnd;
  final String timeZoneLabel;
  final ValueChanged<int> onDigestHourChanged;
  final ValueChanged<String> onChannelsChanged;
  final VoidCallback onQuietChanged;
  final VoidCallback onSave;
  final VoidCallback onRetry;

  /// Renders without its own card when it shares a surface with the profile
  /// block (Screen 18: the two visual focuses compose as one band on mobile).
  final bool embedded;

  @override
  Widget build(BuildContext context) {
    final content = _buildContent(context);
    if (embedded) {
      return content;
    }
    return _SectionCard(child: content);
  }

  Widget _buildContent(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    if (loading) {
      return _NotificationSkeleton(label: l10n.settingsNotificationLoading);
    }

    if (failed && preference == null) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _heading(context, l10n),
          SizedBox(height: spacing.space3),
          UmbraErrorState(
            headline: l10n.settingsNotificationLoadError,
            body: l10n.settingsNotificationIntro,
            retryLabel: l10n.retryLabel,
            onRetry: onRetry,
          ),
        ],
      );
    }

    final quiet = classifyNotificationQuiet(quietStart.text, quietEnd.text);
    final startText = quietStart.text.trim();
    final endText = quietEnd.text.trim();
    final startEmpty = startText.isEmpty;
    final endEmpty = endText.isEmpty;
    final onlyOne = startEmpty != endEmpty;
    final startMalformed = !startEmpty && !isValidQuietClock(startText);
    final endMalformed = !endEmpty && !isValidQuietClock(endText);
    final invalid = quiet.state == NotificationQuietState.invalid;
    final String? startError;
    final String? endError;
    if (!invalid) {
      startError = null;
      endError = null;
    } else if (onlyOne) {
      startError = startEmpty ? l10n.settingsQuietInvalidOne : null;
      endError = endEmpty ? l10n.settingsQuietInvalidOne : null;
    } else {
      startError = startMalformed ? l10n.settingsQuietInvalid : null;
      endError = endMalformed ? l10n.settingsQuietInvalid : null;
    }

    final canEdit = !offline && !saving;
    final canSave = canEdit && quiet.isValid;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _heading(context, l10n),
        SizedBox(height: spacing.space1),
        Text(
          l10n.settingsNotificationIntro,
          style: context.umbraType.body.copyWith(
            color: context.umbraColors.textSecondary,
          ),
        ),
        if (failed) ...[
          SizedBox(height: spacing.space4),
          UmbraInlineNotice(
            message: l10n.settingsNotificationLoadError,
            tone: UmbraNoticeTone.warning,
            actionLabel: l10n.retryLabel,
            onAction: onRetry,
            liveRegion: true,
          ),
        ],
        SizedBox(height: spacing.space4),
        _DigestHourField(
          hour: digestHour,
          timeZoneLabel: timeZoneLabel,
          enabled: canEdit,
          onChanged: onDigestHourChanged,
        ),
        SizedBox(height: spacing.space4),
        Text(
          l10n.settingsChannelsLabel,
          style: context.umbraType.label.copyWith(
            color: context.umbraColors.textSecondary,
          ),
        ),
        SizedBox(height: spacing.space2),
        _ChannelChoices(
          channels: channels,
          canEdit: canEdit,
          onChanged: onChannelsChanged,
        ),
        SizedBox(height: spacing.space2),
        Text(
          l10n.settingsChannelsHint,
          style: context.umbraType.caption.copyWith(
            color: context.umbraColors.textSecondary,
          ),
        ),
        SizedBox(height: spacing.space4),
        Text(
          l10n.settingsQuietHeading,
          style: context.umbraType.label.copyWith(
            color: context.umbraColors.textSecondary,
          ),
        ),
        SizedBox(height: spacing.space1),
        Text(
          l10n.settingsQuietIntro,
          style: context.umbraType.caption.copyWith(
            color: context.umbraColors.textSecondary,
          ),
        ),
        SizedBox(height: spacing.space3),
        _QuietFields(
          start: quietStart,
          end: quietEnd,
          startError: startError,
          endError: endError,
          readOnly: !canEdit,
          onChanged: onQuietChanged,
        ),
        SizedBox(height: spacing.space2),
        _quietNote(context, l10n, quiet),
        if (saved) ...[
          SizedBox(height: spacing.space4),
          UmbraInlineNotice(
            message: l10n.settingsNotificationSaved,
            tone: UmbraNoticeTone.success,
            liveRegion: true,
          ),
        ],
        if (saveFailed) ...[
          SizedBox(height: spacing.space4),
          UmbraInlineNotice(
            message: l10n.settingsNotificationError,
            tone: UmbraNoticeTone.danger,
            liveRegion: true,
          ),
        ],
        if (missing) ...[
          SizedBox(height: spacing.space4),
          UmbraInlineNotice(
            message: l10n.settingsNotificationMissing,
            tone: UmbraNoticeTone.info,
            icon: Icons.schedule_outlined,
            liveRegion: true,
          ),
        ],
        SizedBox(height: spacing.space4),
        UmbraButton(
          label: l10n.settingsSaveNotification,
          expand: true,
          loading: saving,
          onPressed: canSave ? onSave : null,
        ),
      ],
    );
  }

  Widget _heading(BuildContext context, AppLocalizations l10n) {
    return Text(
      l10n.settingsNotificationHeading,
      style: context.umbraType.heading1.copyWith(
        color: context.umbraColors.textPrimary,
      ),
    );
  }

  Widget _quietNote(
    BuildContext context,
    AppLocalizations l10n,
    NotificationQuietWindow quiet,
  ) {
    final style = context.umbraType.caption.copyWith(
      color: context.umbraColors.textSecondary,
    );
    return switch (quiet.state) {
      NotificationQuietState.notSet => Text(
        l10n.settingsQuietNotSet,
        style: style,
      ),
      NotificationQuietState.equal => Text(
        l10n.settingsQuietEqual,
        style: style,
      ),
      NotificationQuietState.overnight => Text(
        l10n.settingsQuietOvernight,
        style: style,
      ),
      NotificationQuietState.daytime => Text(
        l10n.settingsQuietDaytime(quiet.start ?? '', quiet.end ?? ''),
        style: style,
      ),
      NotificationQuietState.invalid => const SizedBox.shrink(),
    };
  }
}

/// The quiet-hours window: two fields beside each other once the column is
/// wide enough for both hints, stacked on the mobile class where two inputs
/// and their guidance would be squeezed (Screen 18 Quiet hours fields).
class _QuietFields extends StatelessWidget {
  const _QuietFields({
    required this.start,
    required this.end,
    required this.startError,
    required this.endError,
    required this.readOnly,
    required this.onChanged,
  });

  final TextEditingController start;
  final TextEditingController end;
  final String? startError;
  final String? endError;
  final bool readOnly;
  final VoidCallback onChanged;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    final startField = UmbraField(
      label: l10n.settingsQuietStartLabel,
      hint: l10n.settingsQuietHint,
      controller: start,
      readOnly: readOnly,
      errorText: startError,
      keyboardType: TextInputType.datetime,
      onChanged: (_) => onChanged(),
    );
    final endField = UmbraField(
      label: l10n.settingsQuietEndLabel,
      hint: l10n.settingsQuietHint,
      controller: end,
      readOnly: readOnly,
      errorText: endError,
      keyboardType: TextInputType.datetime,
      onChanged: (_) => onChanged(),
    );

    final wide = MediaQuery.sizeOf(context).width >= UmbraBreakpoints.tabletMin;
    if (!wide) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          startField,
          SizedBox(height: spacing.space3),
          endField,
        ],
      );
    }

    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Expanded(child: startField),
        SizedBox(width: spacing.space3),
        Expanded(child: endField),
      ],
    );
  }
}

class _ChannelChoices extends StatelessWidget {
  const _ChannelChoices({
    required this.channels,
    required this.canEdit,
    required this.onChanged,
  });

  final String channels;
  final bool canEdit;
  final ValueChanged<String> onChanged;

  static const _options = ['push', 'email', 'both', 'none'];

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    return Column(
      children: [
        for (var index = 0; index < _options.length; index += 2) ...[
          if (index > 0) SizedBox(height: spacing.space2),
          Row(
            children: [
              Expanded(child: _pill(l10n, _options[index])),
              SizedBox(width: spacing.space2),
              Expanded(child: _pill(l10n, _options[index + 1])),
            ],
          ),
        ],
      ],
    );
  }

  Widget _pill(AppLocalizations l10n, String value) {
    return SettingsChoicePill(
      label: switch (value) {
        'push' => l10n.settingsChannelPush,
        'email' => l10n.settingsChannelEmail,
        'both' => l10n.settingsChannelBoth,
        'none' => l10n.settingsChannelNone,
        _ => value,
      },
      selected: channels == value,
      onTap: canEdit ? () => onChanged(value) : null,
    );
  }
}

class _DigestHourField extends StatelessWidget {
  const _DigestHourField({
    required this.hour,
    required this.timeZoneLabel,
    required this.enabled,
    required this.onChanged,
  });

  final int hour;
  final String timeZoneLabel;
  final bool enabled;
  final ValueChanged<int> onChanged;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final type = context.umbraType;

    return InputDecorator(
      decoration: InputDecoration(
        labelText: l10n.settingsDigestHourLabel,
        helperText: l10n.settingsDigestHourZone(timeZoneLabel),
        enabled: enabled,
      ),
      child: DropdownButtonHideUnderline(
        child: DropdownButton<int>(
          value: hour,
          isExpanded: true,
          onChanged: enabled
              ? (value) {
                  if (value != null) {
                    onChanged(value);
                  }
                }
              : null,
          items: [
            for (var value = 0; value < 24; value++)
              DropdownMenuItem<int>(
                value: value,
                child: Text(
                  formatDigestHour(value),
                  style: type.body.copyWith(color: colors.textPrimary),
                ),
              ),
          ],
        ),
      ),
    );
  }
}

class _SectionCard extends StatelessWidget {
  const _SectionCard({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(context.umbraSpace.space4),
      child: child,
    );
  }
}

class _NotificationSkeleton extends StatelessWidget {
  const _NotificationSkeleton({required this.label});

  final String label;

  @override
  Widget build(BuildContext context) {
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    return Semantics(
      container: true,
      label: label,
      child: ExcludeSemantics(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            UmbraSkeleton(
              height: spacing.space5,
              width: spacing.space8 * 2,
              borderRadius: UmbraRadii.sm,
            ),
            SizedBox(height: spacing.space4),
            for (var index = 0; index < 4; index++) ...[
              UmbraSkeleton(
                height: sizing.inputHeight,
                borderRadius: UmbraRadii.md,
              ),
              if (index != 3) SizedBox(height: spacing.space3),
            ],
            SizedBox(height: spacing.space4),
            UmbraSkeleton(
              height: sizing.buttonHeight,
              borderRadius: UmbraRadii.md,
            ),
          ],
        ),
      ),
    );
  }
}
