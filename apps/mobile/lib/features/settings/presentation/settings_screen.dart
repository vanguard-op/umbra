import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_route.dart';
import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../../connections/connections_routes.dart';
import '../../memory/memory_routes.dart';
import '../../policy/policy_routes.dart';
import '../controllers/settings_controller.dart';
import '../data/settings_format.dart';
import '../data/settings_models.dart';
import 'widgets/device_section.dart';
import 'widgets/notification_section.dart';
import 'widgets/privacy_sheet.dart';
import 'widgets/reports_section.dart';
import 'widgets/time_zone_picker.dart';

/// Screen 18: the owner profile, the notification choice, the registered
/// devices, the controls around the shadow, and the privacy and sign-out paths.
///
/// The profile block and the notification section are the two visual focuses;
/// the device list and the secondary links recede beneath them (FEAT-001,
/// FEAT-005, FEAT-012, NFR-019).
class SettingsScreen extends ConsumerStatefulWidget {
  const SettingsScreen({super.key});

  @override
  ConsumerState<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends ConsumerState<SettingsScreen> {
  final _nameController = TextEditingController();
  final _quietStartController = TextEditingController();
  final _quietEndController = TextEditingController();

  String _locale = 'en-US';
  String _timeZone = 'Etc/UTC';
  bool _seeded = false;
  String? _seededUserId;
  bool _saving = false;
  bool _saved = false;
  bool _saveFailed = false;

  int _digestHour = 9;
  String _channels = 'push';
  bool _notificationSeeded = false;
  NotificationPreference? _seededNotification;
  bool _notificationDirty = false;
  bool _savingNotification = false;
  bool _notificationSaved = false;
  bool _notificationSaveFailed = false;

  bool _deviceRemoved = false;
  bool _deviceRemoveFailed = false;

  @override
  void dispose() {
    _nameController.dispose();
    _quietStartController.dispose();
    _quietEndController.dispose();
    super.dispose();
  }

  void _seedIfNeeded(SettingsData data) {
    final user = data.user;
    if (user == null) {
      return;
    }
    if (_seeded && _seededUserId == user.id) {
      return;
    }
    _seeded = true;
    _seededUserId = user.id;
    _nameController.text = user.displayName;
    _locale = user.locale;
    _timeZone = user.timeZone;
  }

  void _seedNotificationIfNeeded(SettingsData data) {
    final preference = data.notification;
    if (preference == null) {
      return;
    }
    if (_notificationSeeded &&
        (_notificationDirty || preference == _seededNotification)) {
      return;
    }
    _notificationSeeded = true;
    _seededNotification = preference;
    _digestHour = preference.digestHour;
    _channels = preference.channels;
    _quietStartController.text = preference.quietStart ?? '';
    _quietEndController.text = preference.quietEnd ?? '';
  }

  void _markDirty() {
    _saved = false;
    _saveFailed = false;
  }

  void _markNotificationDirty() {
    _notificationDirty = true;
    _notificationSaved = false;
    _notificationSaveFailed = false;
  }

  Future<void> _save() async {
    final name = _nameController.text.trim();
    if (name.isEmpty || _saving) {
      return;
    }
    setState(() {
      _saving = true;
      _saved = false;
      _saveFailed = false;
    });

    final result = await ref
        .read(settingsControllerProvider.notifier)
        .saveProfile(displayName: name, locale: _locale, timeZone: _timeZone);

    if (!mounted) {
      return;
    }
    setState(() {
      _saving = false;
      _saved = result.status == SettingsWriteStatus.success;
      _saveFailed = result.status == SettingsWriteStatus.failure;
    });
  }

  Future<void> _saveNotification() async {
    final quiet = classifyNotificationQuiet(
      _quietStartController.text,
      _quietEndController.text,
    );
    if (!quiet.isValid || _savingNotification) {
      return;
    }
    final start = _quietStartController.text.trim();
    final end = _quietEndController.text.trim();
    final preference = NotificationPreference(
      digestHour: _digestHour,
      channels: _channels,
      quietStart: start.isEmpty ? null : start,
      quietEnd: end.isEmpty ? null : end,
    );

    setState(() {
      _savingNotification = true;
      _notificationSaved = false;
      _notificationSaveFailed = false;
    });

    final result = await ref
        .read(settingsControllerProvider.notifier)
        .saveNotification(preference);

    if (!mounted) {
      return;
    }
    setState(() {
      _savingNotification = false;
      _notificationSaved = result.status == SettingsWriteStatus.success;
      _notificationSaveFailed = result.status == SettingsWriteStatus.failure;
      if (_notificationSaved) {
        _notificationDirty = false;
        _seededNotification = preference;
      }
    });
  }

  Future<void> _removePasskey(String passkeyId) async {
    final result = await ref
        .read(settingsControllerProvider.notifier)
        .removePasskey(passkeyId);
    if (!mounted) {
      return;
    }
    setState(() {
      _deviceRemoved = result.status == SettingsWriteStatus.success;
      _deviceRemoveFailed = result.status == SettingsWriteStatus.failure;
    });
  }

  Future<void> _pickTimeZone() async {
    final selected = await TimeZonePicker.show(context, current: _timeZone);
    if (selected == null || !mounted) {
      return;
    }
    setState(() {
      _timeZone = selected;
      _markDirty();
    });
  }

  Future<void> _signOut() async {
    await ref.read(settingsControllerProvider.notifier).signOut();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final provider = settingsControllerProvider;
    final async = ref.watch(provider);

    ref.listen(provider, (previous, next) {
      final data = next.asData?.value;
      final userId = data?.user?.id;
      if (data != null && userId != null && userId != _seededUserId) {
        setState(() => _seedIfNeeded(data));
      }
    });

    return UmbraScaffold(
      appBar: UmbraAppBar(
        title: l10n.settingsTitle,
        leading: IconButton(
          tooltip: l10n.settingsBackHome,
          icon: const BackButtonIcon(),
          onPressed: () => context.go(AppRoute.home.path),
        ),
      ),
      body: async.when(
        loading: () => const _SettingsSkeleton(),
        error: (error, stack) => _SettingsFrame(
          child: UmbraErrorState(
            headline: l10n.settingsLoadError,
            body: l10n.settingsIntro,
            retryLabel: l10n.retryLabel,
            onRetry: () =>
                ref.read(settingsControllerProvider.notifier).retry(),
          ),
        ),
        data: (data) {
          if (data.user == null) {
            return _SettingsFrame(
              child: UmbraErrorState(
                headline: l10n.settingsLoadError,
                body: l10n.settingsIntro,
                retryLabel: l10n.retryLabel,
                onRetry: () =>
                    ref.read(settingsControllerProvider.notifier).retry(),
              ),
            );
          }
          _seedIfNeeded(data);
          _seedNotificationIfNeeded(data);
          return _buildContent(context, data);
        },
      ),
    );
  }

  Widget _buildContent(BuildContext context, SettingsData data) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final wide =
        context.umbra.deviceClass == UmbraDeviceClass.tablet ||
        context.umbra.deviceClass == UmbraDeviceClass.desktop;

    final profile = _ProfileSection(
      embedded: !wide,
      data: data,
      nameController: _nameController,
      locale: _locale,
      timeZone: _timeZone,
      saving: _saving,
      saved: _saved,
      saveFailed: _saveFailed,
      onNameChanged: () => setState(_markDirty),
      onLocaleChanged: (value) => setState(() {
        _locale = value;
        _markDirty();
      }),
      onPickTimeZone: _pickTimeZone,
      onSave: _save,
      onRetry: _save,
    );

    final notification = NotificationSection(
      embedded: !wide,
      preference: data.notification,
      missing: data.notificationMissing,
      loading: data.notificationLoading,
      failed: data.notificationFailed,
      offline: data.offline,
      saving: _savingNotification,
      saved: _notificationSaved,
      saveFailed: _notificationSaveFailed,
      digestHour: _digestHour,
      channels: _channels,
      quietStart: _quietStartController,
      quietEnd: _quietEndController,
      timeZoneLabel: _zoneLabelFrom(l10n, _timeZone),
      onDigestHourChanged: (value) => setState(() {
        _digestHour = value;
        _markNotificationDirty();
      }),
      onChannelsChanged: (value) => setState(() {
        _channels = value;
        _markNotificationDirty();
      }),
      onQuietChanged: () => setState(_markNotificationDirty),
      onSave: _saveNotification,
      onRetry: () =>
          ref.read(settingsControllerProvider.notifier).retryNotification(),
    );

    final devices = DeviceSection(
      passkeys: data.passkeys,
      loading: data.passkeysLoading,
      failed: data.passkeysFailed,
      offline: data.offline,
      removed: _deviceRemoved,
      removeFailed: _deviceRemoveFailed,
      onRetry: () =>
          ref.read(settingsControllerProvider.notifier).retryPasskeys(),
      onRemove: _removePasskey,
    );

    final reports = ReportsSection(
      reports: data.reports,
      threadNames: data.threadNames,
      loading: data.reportsLoading,
      failed: data.reportsFailed,
      offline: data.offline,
      onRetry: () =>
          ref.read(settingsControllerProvider.notifier).retryReports(),
    );

    final controls = _ControlsSection(
      onConnections: () => context.push(ConnectionsRoutes.connections),
      onPolicy: () => context.push(PolicyRoutes.policy),
      onMemory: () => context.push(MemoryRoutes.memory),
      onPrivacy: () => PrivacySheet.show(context),
      onSignOut: _signOut,
      onRetry: () => ref.read(settingsControllerProvider.notifier).retry(),
      failed: data.failed,
    );

    return SingleChildScrollView(
      padding: EdgeInsets.symmetric(
        horizontal: wide ? spacing.space6 : spacing.space4,
        vertical: spacing.space4,
      ),
      child: Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: spacing.space8 * 14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (data.offline) ...[
                UmbraInlineNotice(
                  message: l10n.settingsOfflineBody,
                  tone: UmbraNoticeTone.warning,
                  icon: Icons.cloud_off_outlined,
                ),
                SizedBox(height: spacing.space5),
              ],
              if (wide) ...[
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(flex: 3, child: profile),
                    SizedBox(width: spacing.space6),
                    Expanded(flex: 2, child: notification),
                  ],
                ),
                SizedBox(height: spacing.space6),
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(flex: 3, child: devices),
                    SizedBox(width: spacing.space6),
                    Expanded(flex: 2, child: controls),
                  ],
                ),
                SizedBox(height: spacing.space6),
                reports,
              ] else ...[
                UmbraSurface(
                  tone: UmbraSurfaceTone.secondary,
                  padding: EdgeInsets.all(spacing.space4),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      profile,
                      Divider(height: spacing.space3),
                      notification,
                    ],
                  ),
                ),
                SizedBox(height: spacing.space6),
                devices,
                SizedBox(height: spacing.space6),
                reports,
                SizedBox(height: spacing.space6),
                controls,
              ],
            ],
          ),
        ),
      ),
    );
  }
}

class _ProfileSection extends StatelessWidget {
  const _ProfileSection({
    required this.data,
    required this.nameController,
    required this.locale,
    required this.timeZone,
    required this.saving,
    required this.saved,
    required this.saveFailed,
    required this.onNameChanged,
    required this.onLocaleChanged,
    required this.onPickTimeZone,
    required this.onSave,
    required this.onRetry,
    this.embedded = false,
  });

  final SettingsData data;
  final TextEditingController nameController;
  final String locale;
  final String timeZone;
  final bool saving;
  final bool saved;
  final bool saveFailed;
  final VoidCallback onNameChanged;
  final ValueChanged<String> onLocaleChanged;
  final VoidCallback onPickTimeZone;
  final VoidCallback onSave;
  final VoidCallback onRetry;

  /// Renders without its own card when it shares the focus surface with the
  /// notification section on mobile (Screen 18 Visual Focus).
  final bool embedded;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final user = data.user;
    final name = nameController.text.trim();
    final nameError = name.isEmpty ? l10n.profileNameRequired : null;
    final canSave = !data.offline && !saving && name.isNotEmpty;

    final locales = <String>['en-US', 'en-GB'];
    if (!locales.contains(locale)) {
      locales.add(locale);
    }

    // The profile block is one of the screen's two visual focuses. On mobile
    // it stays compact: the save action shares the heading row, the email sits
    // on one line, and the locale and time zone share a row, so the
    // notification controls still reach the first view (Screen 18 Visual
    // Focus, Design note).
    final language = _LocaleField(
      label: l10n.localeLabel,
      value: locale,
      options: {for (final value in locales) value: _localeLabel(l10n, value)},
      onChanged: data.offline ? null : onLocaleChanged,
    );

    final content = Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Wrap(
          alignment: WrapAlignment.spaceBetween,
          crossAxisAlignment: WrapCrossAlignment.center,
          spacing: spacing.space3,
          runSpacing: spacing.space2,
          children: [
            Text(
              l10n.settingsProfileHeading,
              style: type.heading1.copyWith(color: colors.textPrimary),
            ),
            UmbraButton(
              label: l10n.settingsSaveProfile,
              loading: saving,
              onPressed: canSave ? onSave : null,
            ),
          ],
        ),
        SizedBox(height: spacing.space1),
        Text(
          l10n.settingsProfileIntro,
          style: type.body.copyWith(color: colors.textSecondary),
        ),
        if (saved) ...[
          SizedBox(height: spacing.space3),
          UmbraInlineNotice(
            message: l10n.settingsProfileSaved,
            tone: UmbraNoticeTone.success,
            liveRegion: true,
          ),
        ],
        if (saveFailed) ...[
          SizedBox(height: spacing.space3),
          UmbraInlineNotice(
            message: l10n.settingsProfileError,
            tone: UmbraNoticeTone.danger,
            actionLabel: l10n.retryLabel,
            onAction: onRetry,
            liveRegion: true,
          ),
        ],
        SizedBox(height: spacing.space4),
        UmbraField(
          label: l10n.displayNameLabel,
          hint: l10n.displayNameHint,
          controller: nameController,
          readOnly: data.offline,
          errorText: nameError,
          onChanged: (_) => onNameChanged(),
        ),
        SizedBox(height: spacing.space3),
        _ReadOnlyField(
          label: l10n.settingsEmailLabel,
          value: user?.email ?? '',
          helper: l10n.settingsEmailHint,
        ),
        SizedBox(height: spacing.space3),
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(flex: 5, child: language),
            SizedBox(width: spacing.space4),
            Expanded(
              flex: 4,
              child: _PickerField(
                label: l10n.timeZoneLabel,
                value: _zoneLabelFrom(l10n, timeZone),
                onTap: data.offline ? null : onPickTimeZone,
              ),
            ),
          ],
        ),
        SizedBox(height: spacing.space1),
        Text(
          l10n.timeZoneHint,
          style: type.caption.copyWith(color: colors.textSecondary),
        ),
      ],
    );

    if (embedded) {
      return content;
    }
    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(spacing.space4),
      child: content,
    );
  }

  String _localeLabel(AppLocalizations l10n, String value) {
    return switch (value) {
      'en-US' => l10n.localeEnUs,
      'en-GB' => l10n.localeEnGb,
      _ => value,
    };
  }
}

class _ControlsSection extends StatelessWidget {
  const _ControlsSection({
    required this.onConnections,
    required this.onPolicy,
    required this.onMemory,
    required this.onPrivacy,
    required this.onSignOut,
    required this.onRetry,
    required this.failed,
  });

  final VoidCallback onConnections;
  final VoidCallback onPolicy;
  final VoidCallback onMemory;
  final VoidCallback onPrivacy;
  final VoidCallback onSignOut;
  final VoidCallback onRetry;
  final bool failed;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(spacing.space4),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            l10n.settingsControlsHeading,
            style: type.heading2.copyWith(color: colors.textPrimary),
          ),
          if (failed) ...[
            SizedBox(height: spacing.space3),
            UmbraErrorState(
              headline: l10n.settingsLoadError,
              body: l10n.settingsIntro,
              retryLabel: l10n.retryLabel,
              onRetry: onRetry,
            ),
          ],
          SizedBox(height: spacing.space2),
          UmbraListRow(
            title: l10n.settingsConnectionsTitle,
            subtitle: l10n.settingsConnectionsAction,
            leading: Icon(Icons.link, size: context.umbraSize.iconLg),
            trailing: Icon(
              Icons.chevron_right,
              size: context.umbraSize.iconMd,
              color: colors.textSecondary,
            ),
            onTap: onConnections,
            showDivider: true,
          ),
          UmbraListRow(
            title: l10n.settingsPolicyTitle,
            subtitle: l10n.settingsPolicyAction,
            leading: Icon(
              Icons.policy_outlined,
              size: context.umbraSize.iconLg,
            ),
            trailing: Icon(
              Icons.chevron_right,
              size: context.umbraSize.iconMd,
              color: colors.textSecondary,
            ),
            onTap: onPolicy,
            showDivider: true,
          ),
          UmbraListRow(
            title: l10n.settingsMemoryTitle,
            subtitle: l10n.settingsMemoryAction,
            leading: Icon(
              Icons.psychology_alt_outlined,
              size: context.umbraSize.iconLg,
            ),
            trailing: Icon(
              Icons.chevron_right,
              size: context.umbraSize.iconMd,
              color: colors.textSecondary,
            ),
            onTap: onMemory,
            showDivider: true,
          ),
          UmbraListRow(
            title: l10n.settingsPrivacyTitle,
            subtitle: l10n.settingsPrivacyAction,
            leading: Icon(
              Icons.shield_outlined,
              size: context.umbraSize.iconLg,
            ),
            trailing: Icon(
              Icons.chevron_right,
              size: context.umbraSize.iconMd,
              color: colors.textSecondary,
            ),
            onTap: onPrivacy,
            showDivider: true,
          ),
          SizedBox(height: spacing.space6),
          Text(
            l10n.settingsSignOutHint,
            style: type.caption.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: spacing.space2),
          UmbraButton(
            label: l10n.settingsSignOut,
            icon: Icons.logout,
            variant: UmbraButtonVariant.secondary,
            onPressed: onSignOut,
          ),
        ],
      ),
    );
  }
}

class _ReadOnlyField extends StatelessWidget {
  const _ReadOnlyField({
    required this.label,
    required this.value,
    required this.helper,
  });

  final String label;
  final String value;
  final String helper;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              label,
              style: type.label.copyWith(color: colors.textSecondary),
            ),
            SizedBox(width: spacing.space3),
            Expanded(
              child: SelectableText(
                value,
                style: type.body.copyWith(color: colors.textPrimary),
              ),
            ),
          ],
        ),
        SizedBox(height: spacing.space1),
        Text(helper, style: type.caption.copyWith(color: colors.textSecondary)),
      ],
    );
  }
}

/// The profile locale choice, kept as a field rather than a pill row so two
/// long locale names do not add a second line to the compact profile block
/// (Screen 18 Visual Focus, Design note).
class _LocaleField extends StatelessWidget {
  const _LocaleField({
    required this.label,
    required this.value,
    required this.options,
    required this.onChanged,
  });

  final String label;
  final String value;
  final Map<String, String> options;
  final ValueChanged<String>? onChanged;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final type = context.umbraType;
    final enabled = onChanged != null;

    return InputDecorator(
      decoration: InputDecoration(labelText: label, enabled: enabled),
      child: DropdownButtonHideUnderline(
        child: DropdownButton<String>(
          value: value,
          isExpanded: true,
          onChanged: enabled
              ? (selected) {
                  if (selected != null) {
                    onChanged!(selected);
                  }
                }
              : null,
          items: [
            for (final entry in options.entries)
              DropdownMenuItem<String>(
                value: entry.key,
                child: Text(
                  entry.value,
                  style: type.body.copyWith(color: colors.textPrimary),
                ),
              ),
          ],
        ),
      ),
    );
  }
}

class _PickerField extends StatelessWidget {
  const _PickerField({
    required this.label,
    required this.value,
    required this.onTap,
  });

  final String label;
  final String value;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final enabled = onTap != null;

    return Semantics(
      button: true,
      enabled: enabled,
      label: '$label, $value',
      child: ExcludeSemantics(
        child: Material(
          type: MaterialType.transparency,
          child: InkWell(
            onTap: onTap,
            borderRadius: BorderRadius.circular(UmbraRadii.md),
            focusColor: colors.dusk100,
            child: InputDecorator(
              decoration: InputDecoration(
                labelText: label,
                suffixIcon: Icon(
                  Icons.expand_more,
                  size: sizing.iconMd,
                  color: colors.textSecondary,
                ),
              ),
              child: Text(
                value,
                style: type.body.copyWith(
                  color: enabled ? colors.textPrimary : colors.textSecondary,
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

String _zoneLabelFrom(AppLocalizations l10n, String zone) {
  return zone == 'Etc/UTC' ? l10n.timeZoneUtcLabel : zone.replaceAll('_', ' ');
}

class _SettingsFrame extends StatelessWidget {
  const _SettingsFrame({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    final spacing = context.umbraSpace;
    return SingleChildScrollView(
      padding: EdgeInsets.all(spacing.space4),
      child: Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: spacing.space8 * 10),
          child: child,
        ),
      ),
    );
  }
}

class _SettingsSkeleton extends StatelessWidget {
  const _SettingsSkeleton();

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    return Semantics(
      container: true,
      label: l10n.settingsLoading,
      child: ExcludeSemantics(
        child: SingleChildScrollView(
          padding: EdgeInsets.all(spacing.space4),
          child: Center(
            child: ConstrainedBox(
              constraints: BoxConstraints(maxWidth: spacing.space8 * 14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  for (var section = 0; section < 2; section++) ...[
                    UmbraSurface(
                      tone: UmbraSurfaceTone.secondary,
                      padding: EdgeInsets.all(spacing.space4),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          UmbraSkeleton(
                            height: spacing.space5,
                            width: spacing.space8 * 2,
                            borderRadius: UmbraRadii.sm,
                          ),
                          SizedBox(height: spacing.space4),
                          for (var index = 0; index < 3; index++) ...[
                            UmbraSkeleton(
                              height: sizing.inputHeight,
                              borderRadius: UmbraRadii.md,
                            ),
                            SizedBox(height: spacing.space3),
                          ],
                          UmbraButton(
                            label: section == 0
                                ? l10n.settingsSaveProfile
                                : l10n.settingsSaveNotification,
                            expand: true,
                            onPressed: null,
                          ),
                        ],
                      ),
                    ),
                    SizedBox(height: spacing.space6),
                  ],
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
