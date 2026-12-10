import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/settings_format.dart';
import '../../data/settings_models.dart';
import 'settings_choice_pill.dart';
import 'settings_value_field.dart';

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
    required this.digestHourController,
    required this.channels,
    required this.quietStart,
    required this.quietEnd,
    required this.timeZoneLabel,
    required this.onPickDigestHour,
    required this.onChannelsChanged,
    required this.onPickQuietStart,
    required this.onPickQuietEnd,
    required this.onClearQuiet,
    required this.onSave,
    required this.onRetry,
  });

  final NotificationPreference? preference;
  final bool missing;
  final bool loading;
  final bool failed;
  final bool offline;
  final bool saving;
  final bool saved;
  final bool saveFailed;
  final TextEditingController digestHourController;
  final String channels;
  final TextEditingController quietStart;
  final TextEditingController quietEnd;
  final String timeZoneLabel;
  final VoidCallback onPickDigestHour;
  final ValueChanged<String> onChannelsChanged;
  final VoidCallback onPickQuietStart;
  final VoidCallback onPickQuietEnd;
  final VoidCallback onClearQuiet;
  final VoidCallback onSave;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return _SectionCard(child: _buildContent(context));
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
        SettingsValueField(
          label: l10n.settingsDigestHourLabel,
          controller: digestHourController,
          picker: true,
          onTap: canEdit ? onPickDigestHour : null,
        ),
        SizedBox(height: spacing.space1),
        Text(
          l10n.settingsDigestHourZone(timeZoneLabel),
          style: context.umbraType.caption.copyWith(
            color: context.umbraColors.textSecondary,
          ),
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
          noWindow: startEmpty && endEmpty,
          onPickStart: onPickQuietStart,
          onPickEnd: onPickQuietEnd,
          onClear: onClearQuiet,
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

/// The quiet-hours window: two 24-hour pickers and the No quiet hours option
/// (Screen 18 Quiet hours fields, FEAT-012).
///
/// A time is chosen from the picker rather than typed, so a half-set window
/// cannot come from the form. The two pickers share a row once the column is
/// wide enough for both, and the option clears the pair in one tap.
class _QuietFields extends StatelessWidget {
  const _QuietFields({
    required this.start,
    required this.end,
    required this.startError,
    required this.endError,
    required this.readOnly,
    required this.noWindow,
    required this.onPickStart,
    required this.onPickEnd,
    required this.onClear,
  });

  final TextEditingController start;
  final TextEditingController end;
  final String? startError;
  final String? endError;
  final bool readOnly;
  final bool noWindow;
  final VoidCallback onPickStart;
  final VoidCallback onPickEnd;
  final VoidCallback onClear;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    final startField = SettingsValueField(
      label: l10n.settingsQuietStartLabel,
      controller: start,
      picker: true,
      placeholder: l10n.settingsQuietUnsetValue,
      errorText: startError,
      onTap: readOnly ? null : onPickStart,
    );
    final endField = SettingsValueField(
      label: l10n.settingsQuietEndLabel,
      controller: end,
      picker: true,
      placeholder: l10n.settingsQuietUnsetValue,
      errorText: endError,
      onTap: readOnly ? null : onPickEnd,
    );

    final wide = MediaQuery.sizeOf(context).width >= UmbraBreakpoints.tabletMin;
    final fields = wide
        ? Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(child: startField),
              SizedBox(width: spacing.space3),
              Expanded(child: endField),
            ],
          )
        : Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              startField,
              SizedBox(height: spacing.space3),
              endField,
            ],
          );

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        fields,
        SizedBox(height: spacing.space3),
        Align(
          alignment: Alignment.centerLeft,
          child: SettingsChoicePill(
            label: l10n.settingsQuietNone,
            selected: noWindow,
            onTap: readOnly ? null : onClear,
          ),
        ),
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
    final deviceClass = context.umbra.deviceClass;
    // One column layouts flow the pills at their natural width so the whole
    // choice reaches the first view. The narrower notification card in the two
    // column layouts keeps an even two-by-two grid instead of orphaning the
    // last option (Screen 18 notification choice).
    if (deviceClass == UmbraDeviceClass.mobile ||
        deviceClass == UmbraDeviceClass.phablet) {
      return Wrap(
        spacing: spacing.space2,
        runSpacing: spacing.space2,
        children: [for (final option in _options) _pill(l10n, option)],
      );
    }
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
