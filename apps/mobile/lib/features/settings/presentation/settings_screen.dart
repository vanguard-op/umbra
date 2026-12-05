import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_route.dart';
import '../../../app/theme/umbra_theme.dart';
import '../../../core/api/api_failure.dart';
import '../../../core/api/api_models.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../../../core/widgets/umbra_state_views.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/settings_controller.dart';
import '../data/settings_providers.dart';
import '../settings_routes.dart';
import 'widgets/privacy_sheet.dart';
import 'widgets/time_zone_picker.dart';

/// Screen 18 (Phase 1 slice): Settings (FEAT-001, FEAT-005, FEAT-012).
///
/// The profile block owns the first view: it is the region that changes how the
/// owner appears and how the shadow reads the clock. Policy, Shadow memory, and
/// the privacy controls sit beside it as quieter surfaces. The notification
/// section arrives with FEAT-012 and the passkey device list with its own task.
class SettingsScreen extends ConsumerStatefulWidget {
  const SettingsScreen({super.key});

  @override
  ConsumerState<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends ConsumerState<SettingsScreen> {
  late final TextEditingController _name;
  late String _locale;
  late String _timeZone;
  bool _seeded = false;
  bool _nameTouched = false;
  bool _saved = false;
  bool _saving = false;
  bool _signingOut = false;
  ApiFailure? _failure;

  @override
  void initState() {
    super.initState();
    final user = ref.read(sessionStateProvider).value?.user;
    _name = TextEditingController(text: user?.displayName ?? '');
    _locale = user?.locale ?? 'en-US';
    _timeZone = user?.timeZone ?? 'Etc/UTC';
    _seeded = user != null;
  }

  @override
  void dispose() {
    _name.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final data = ref.watch(settingsControllerProvider);
    final online = ref.watch(isOnlineProvider) != false;

    final loadedUser = data.value?.user;
    if (!_seeded && loadedUser != null) {
      _name.text = loadedUser.displayName;
      _locale = loadedUser.locale;
      _timeZone = loadedUser.timeZone;
      _seeded = true;
    }

    final device = umbraDeviceClassForWidth(MediaQuery.sizeOf(context).width);
    final horizontal = device == UmbraDeviceClass.mobile
        ? context.umbraSpace.space5
        : context.umbraSpace.space6;
    final maxWidth = switch (device) {
      UmbraDeviceClass.mobile => double.infinity,
      UmbraDeviceClass.tablet => context.umbraSpace.space8 * 12,
      UmbraDeviceClass.desktop => context.umbraSpace.space8 * 14,
    };

    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          tooltip: l10n.settingsBackHome,
          icon: const Icon(Icons.arrow_back),
          onPressed: _back,
        ),
        title: Text(l10n.settingsTitle),
      ),
      body: SafeArea(
        bottom: false,
        child: Center(
          child: ConstrainedBox(
            constraints: BoxConstraints(maxWidth: maxWidth),
            child: data.when(
              skipLoadingOnRefresh: true,
              loading: () => _SettingsSkeleton(horizontal: horizontal),
              error: (error, stack) => _SettingsFailure(
                horizontal: horizontal,
                onRetry: () =>
                    ref.read(settingsControllerProvider.notifier).retry(),
              ),
              data: (value) => _buildContent(
                context,
                value,
                online: online,
                zones: ref.watch(settingsTimeZonesProvider),
                horizontal: horizontal,
                l10n: l10n,
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildContent(
    BuildContext context,
    SettingsData data, {
    required bool online,
    required List<String> zones,
    required double horizontal,
    required AppLocalizations l10n,
  }) {
    final space = context.umbraSpace;
    final user = data.user;
    final name = _name.text.trim();
    final nameLength = _name.text.characters.length;
    final nameTooLong = nameLength > 80;
    final nameInvalid = name.isEmpty || nameTooLong;
    final canSave =
        online && !_saving && !_signingOut && user != null && !nameInvalid;

    if (user == null) {
      return SingleChildScrollView(
        padding: EdgeInsets.fromLTRB(
          horizontal,
          space.space5,
          horizontal,
          space.space8,
        ),
        child: UmbraEmptyState(
          icon: Icons.cloud_off_outlined,
          headline: l10n.settingsLoadError,
          actionLabel: l10n.retryLabel,
          onAction: () => ref.read(settingsControllerProvider.notifier).retry(),
        ),
      );
    }

    return SingleChildScrollView(
      padding: EdgeInsets.fromLTRB(
        horizontal,
        space.space5,
        horizontal,
        space.space8,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (data.offline) ...[
            UmbraOfflineNotice(
              message:
                  '${l10n.settingsOfflineTitle}. ${l10n.settingsOfflineBody}',
            ),
            SizedBox(height: space.space4),
          ],
          if (data.failed && !data.offline) ...[
            UmbraInlineError(
              message: l10n.settingsLoadError,
              retryLabel: l10n.retryLabel,
              onRetry: () =>
                  ref.read(settingsControllerProvider.notifier).retry(),
            ),
            SizedBox(height: space.space4),
          ],
          _ProfileCard(
            user: user,
            name: _name,
            nameLength: nameLength,
            nameInvalid: _nameTouched && nameInvalid,
            nameTooLong: nameTooLong,
            locale: _locale,
            timeZone: _timeZone,
            saving: _saving,
            saved: _saved,
            failure: _failure,
            online: online,
            onNameChanged: () => setState(() {
              _nameTouched = true;
              _saved = false;
            }),
            onLocaleChanged: (value) {
              setState(() {
                _locale = value;
                _saved = false;
              });
            },
            onTimeZoneTap: () => _pickTimeZone(zones),
            onSave: canSave ? _save : null,
            onRetry: _save,
          ),
          SizedBox(height: space.space5),
          _ControlsCard(
            onPolicy: () => context.push(SettingsRoutes.policy),
            onMemory: () => context.push(SettingsRoutes.memory),
            onPrivacy: _openPrivacy,
          ),
          SizedBox(height: space.space6),
          const Divider(),
          SizedBox(height: space.space4),
          _SignOutSection(
            busy: _signingOut,
            onSignOut: _signingOut ? null : _signOut,
          ),
        ],
      ),
    );
  }

  void _back() {
    if (context.canPop()) {
      context.pop();
      return;
    }
    context.go(AppRoute.home.path);
  }

  Future<void> _pickTimeZone(List<String> zones) async {
    if (_saving) {
      return;
    }
    final selected = await showSettingsTimeZonePicker(
      context,
      zones: zones,
      selected: _timeZone,
    );
    if (selected == null || !mounted) {
      return;
    }
    setState(() {
      _timeZone = selected;
      _saved = false;
    });
  }

  Future<void> _save() async {
    final name = _name.text.trim();
    if (name.isEmpty || _name.text.characters.length > 80 || _saving) {
      setState(() => _nameTouched = true);
      return;
    }
    setState(() {
      _saving = true;
      _saved = false;
      _failure = null;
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
      _failure = result.failure;
    });
  }

  Future<void> _openPrivacy() async {
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      builder: (context) => const SettingsPrivacySheet(),
    );
  }

  Future<void> _signOut() async {
    setState(() => _signingOut = true);
    await ref.read(settingsControllerProvider.notifier).signOut();
    if (mounted) {
      setState(() => _signingOut = false);
    }
  }
}

class _ProfileCard extends StatelessWidget {
  const _ProfileCard({
    required this.user,
    required this.name,
    required this.nameLength,
    required this.nameInvalid,
    required this.nameTooLong,
    required this.locale,
    required this.timeZone,
    required this.saving,
    required this.saved,
    required this.failure,
    required this.online,
    required this.onNameChanged,
    required this.onLocaleChanged,
    required this.onTimeZoneTap,
    required this.onSave,
    required this.onRetry,
  });

  final User user;
  final TextEditingController name;
  final int nameLength;
  final bool nameInvalid;
  final bool nameTooLong;
  final String locale;
  final String timeZone;
  final bool saving;
  final bool saved;
  final ApiFailure? failure;
  final bool online;
  final VoidCallback onNameChanged;
  final ValueChanged<String> onLocaleChanged;
  final VoidCallback onTimeZoneTap;
  final VoidCallback? onSave;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final device = umbraDeviceClassForWidth(MediaQuery.sizeOf(context).width);
    final nameGap = space.space1;
    final cardInset = space.space5;

    final nameField = _FieldGroup(
      label: l10n.displayNameLabel,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          TextField(
            key: const ValueKey('settings-name'),
            controller: name,
            enabled: !saving,
            textInputAction: TextInputAction.next,
            maxLines: 1,
            onChanged: (_) => onNameChanged(),
            decoration: InputDecoration(
              hintText: l10n.displayNameHint,
              errorText: nameInvalid
                  ? (nameTooLong
                        ? l10n.displayNameTooLong
                        : l10n.profileNameRequired)
                  : null,
            ),
          ),
          if (nameLength >= 70)
            Align(
              alignment: AlignmentDirectional.centerEnd,
              child: Padding(
                padding: EdgeInsets.only(top: nameGap),
                child: Text(
                  l10n.displayNameCounter(nameLength),
                  style: tokens.typography.caption.copyWith(
                    color: nameTooLong
                        ? colors.crimson700
                        : colors.textSecondary,
                  ),
                ),
              ),
            ),
        ],
      ),
    );

    final localeField = _FieldGroup(
      label: l10n.localeLabel,
      child: DropdownButtonFormField<String>(
        key: ValueKey('settings-locale-$locale'),
        initialValue: locale,
        isExpanded: true,
        decoration: const InputDecoration(),
        items: [
          DropdownMenuItem(value: 'en-US', child: Text(l10n.localeEnUs)),
          DropdownMenuItem(value: 'en-GB', child: Text(l10n.localeEnGb)),
        ],
        onChanged: saving
            ? null
            : (value) {
                if (value != null) {
                  onLocaleChanged(value);
                }
              },
      ),
    );

    final zoneField = _FieldGroup(
      label: l10n.timeZoneLabel,
      helper: l10n.timeZoneHint,
      child: _TimeZoneField(
        timeZone: timeZone,
        onTap: saving ? null : onTimeZoneTap,
      ),
    );

    return Container(
      padding: EdgeInsets.all(cardInset),
      decoration: BoxDecoration(
        color: colors.surfaceSecondary,
        borderRadius: BorderRadius.circular(UmbraRadii.lg),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Semantics(
            header: true,
            child: Text(
              l10n.settingsProfileHeading,
              style: tokens.typography.heading2.copyWith(
                color: colors.textPrimary,
              ),
            ),
          ),
          SizedBox(height: space.space1),
          Text(
            l10n.settingsProfileIntro,
            style: tokens.typography.body.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: space.space4),
          Text(
            l10n.settingsEmailLabel,
            style: tokens.typography.label.copyWith(
              color: colors.textSecondary,
              fontWeight: FontWeight.w500,
            ),
          ),
          SizedBox(height: space.space1),
          Text(
            user.email,
            style: tokens.typography.body.copyWith(color: colors.textPrimary),
          ),
          SizedBox(height: space.space1),
          Text(
            l10n.settingsEmailHint,
            style: tokens.typography.caption.copyWith(
              color: colors.textSecondary,
            ),
          ),
          SizedBox(height: space.space5),
          if (device == UmbraDeviceClass.mobile) ...[
            nameField,
            SizedBox(height: space.space4),
            localeField,
            SizedBox(height: space.space4),
            zoneField,
          ] else
            Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                nameField,
                SizedBox(height: space.space4),
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(child: localeField),
                    SizedBox(width: space.space4),
                    Expanded(child: zoneField),
                  ],
                ),
              ],
            ),
          if (failure != null) ...[
            SizedBox(height: space.space4),
            UmbraInlineError(
              message: l10n.settingsProfileError,
              retryLabel: l10n.retryLabel,
              onRetry: onRetry,
            ),
          ],
          if (saved) ...[
            SizedBox(height: space.space4),
            _SuccessNotice(message: l10n.settingsProfileSaved),
          ],
          SizedBox(height: space.space5),
          Wrap(
            spacing: space.space3,
            runSpacing: space.space2,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              FilledButton(
                key: const ValueKey('settings-save'),
                onPressed: onSave,
                child: saving
                    ? SizedBox(
                        width: tokens.sizing.iconSm,
                        height: tokens.sizing.iconSm,
                        child: const CircularProgressIndicator(strokeWidth: 2),
                      )
                    : Text(l10n.settingsSaveProfile),
              ),
              if (!online)
                ConstrainedBox(
                  constraints: BoxConstraints(maxWidth: space.space8 * 6),
                  child: Text(
                    l10n.settingsOfflineBody,
                    style: tokens.typography.caption.copyWith(
                      color: colors.textSecondary,
                    ),
                  ),
                ),
            ],
          ),
        ],
      ),
    );
  }
}

class _FieldGroup extends StatelessWidget {
  const _FieldGroup({required this.label, required this.child, this.helper});

  final String label;
  final Widget child;
  final String? helper;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          label,
          style: tokens.typography.label.copyWith(
            color: colors.textSecondary,
            fontWeight: FontWeight.w500,
          ),
        ),
        SizedBox(height: space.space2),
        child,
        if (helper != null) ...[
          SizedBox(height: space.space1),
          Text(
            helper!,
            style: tokens.typography.caption.copyWith(
              color: colors.textSecondary,
            ),
          ),
        ],
      ],
    );
  }
}

class _TimeZoneField extends StatelessWidget {
  const _TimeZoneField({required this.timeZone, required this.onTap});

  final String timeZone;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final inputs = tokens.inputs;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final label = timeZone == 'Etc/UTC' ? l10n.timeZoneUtcLabel : timeZone;
    final inset = space.space4;

    return Semantics(
      button: true,
      label: '${l10n.timeZoneLabel}: $label',
      child: Material(
        color: inputs.defaultState.backgroundColor,
        clipBehavior: Clip.antiAlias,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(inputs.borderRadius),
          side: BorderSide(color: inputs.defaultState.borderColor),
        ),
        child: InkWell(
          onTap: onTap,
          child: SizedBox(
            height: inputs.height,
            child: Padding(
              padding: EdgeInsets.symmetric(horizontal: inset),
              child: Row(
                children: [
                  Expanded(
                    child: Text(
                      label,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: tokens.typography.body.copyWith(
                        color: inputs.defaultState.textColor,
                      ),
                    ),
                  ),
                  Icon(
                    Icons.expand_more,
                    size: tokens.sizing.iconMd,
                    color: colors.textSecondary,
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _ControlsCard extends StatelessWidget {
  const _ControlsCard({
    required this.onPolicy,
    required this.onMemory,
    required this.onPrivacy,
  });

  final VoidCallback onPolicy;
  final VoidCallback onMemory;
  final VoidCallback onPrivacy;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final inset = space.space5;

    return Container(
      padding: EdgeInsets.all(inset),
      decoration: BoxDecoration(
        color: colors.surfaceSecondary,
        borderRadius: BorderRadius.circular(UmbraRadii.lg),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Semantics(
            header: true,
            child: Text(
              l10n.settingsControlsHeading,
              style: tokens.typography.heading2.copyWith(
                color: colors.textPrimary,
              ),
            ),
          ),
          SizedBox(height: space.space3),
          _ControlRow(
            title: l10n.settingsPolicyTitle,
            caption: l10n.settingsPolicyAction,
            onTap: onPolicy,
          ),
          SizedBox(height: space.space2),
          _ControlRow(
            title: l10n.settingsMemoryTitle,
            caption: l10n.settingsMemoryAction,
            onTap: onMemory,
          ),
          SizedBox(height: space.space2),
          _ControlRow(
            title: l10n.settingsPrivacyTitle,
            caption: l10n.settingsPrivacyAction,
            onTap: onPrivacy,
          ),
        ],
      ),
    );
  }
}

class _ControlRow extends StatelessWidget {
  const _ControlRow({
    required this.title,
    required this.caption,
    required this.onTap,
  });

  final String title;
  final String caption;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;

    return Material(
      color: colors.surface,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(UmbraRadii.md),
        side: BorderSide(color: colors.border),
      ),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: ConstrainedBox(
          constraints: BoxConstraints(minHeight: tokens.sizing.buttonHeight),
          child: Padding(
            padding: EdgeInsets.symmetric(
              horizontal: space.space4,
              vertical: space.space3,
            ),
            child: Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        title,
                        style: tokens.typography.label.copyWith(
                          color: colors.textPrimary,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                      SizedBox(height: space.space1),
                      Text(
                        caption,
                        style: tokens.typography.caption.copyWith(
                          color: colors.textSecondary,
                        ),
                      ),
                    ],
                  ),
                ),
                SizedBox(width: space.space3),
                Icon(
                  Icons.chevron_right,
                  size: tokens.sizing.iconMd,
                  color: colors.textSecondary,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _SuccessNotice extends StatelessWidget {
  const _SuccessNotice({required this.message});

  final String message;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final inset = space.space3;

    return Semantics(
      liveRegion: true,
      child: Container(
        padding: EdgeInsets.all(inset),
        decoration: BoxDecoration(
          color: colors.sage100,
          borderRadius: BorderRadius.circular(UmbraRadii.md),
        ),
        child: Row(
          children: [
            Icon(
              Icons.check_circle_outline,
              size: tokens.sizing.iconMd,
              color: colors.sage700,
            ),
            SizedBox(width: space.space2),
            Expanded(
              child: Text(
                message,
                style: tokens.typography.caption.copyWith(
                  color: colors.sage900,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _SignOutSection extends StatelessWidget {
  const _SignOutSection({required this.busy, required this.onSignOut});

  final bool busy;
  final VoidCallback? onSignOut;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;

    return Wrap(
      alignment: WrapAlignment.spaceBetween,
      crossAxisAlignment: WrapCrossAlignment.center,
      spacing: space.space4,
      runSpacing: space.space2,
      children: [
        ConstrainedBox(
          constraints: BoxConstraints(maxWidth: space.space8 * 7),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                l10n.settingsSignOut,
                style: tokens.typography.label.copyWith(
                  color: colors.textPrimary,
                  fontWeight: FontWeight.w500,
                ),
              ),
              SizedBox(height: space.space1),
              Text(
                l10n.settingsSignOutHint,
                style: tokens.typography.caption.copyWith(
                  color: colors.textSecondary,
                ),
              ),
            ],
          ),
        ),
        OutlinedButton(
          onPressed: onSignOut,
          child: busy
              ? SizedBox(
                  width: tokens.sizing.iconSm,
                  height: tokens.sizing.iconSm,
                  child: const CircularProgressIndicator(strokeWidth: 2),
                )
              : Text(l10n.settingsSignOut),
        ),
      ],
    );
  }
}

class _SettingsSkeleton extends StatelessWidget {
  const _SettingsSkeleton({required this.horizontal});

  final double horizontal;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final space = context.umbraSpace;
    final tokens = context.umbra;
    final inset = space.space5;

    return Semantics(
      label: l10n.settingsLoading,
      child: ListView(
        padding: EdgeInsets.fromLTRB(
          horizontal,
          space.space5,
          horizontal,
          space.space8,
        ),
        children: [
          Container(
            padding: EdgeInsets.all(inset),
            decoration: BoxDecoration(
              color: tokens.colors.surfaceSecondary,
              borderRadius: BorderRadius.circular(UmbraRadii.lg),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                UmbraSkeletonBox(height: space.space5, width: space.space8 * 2),
                SizedBox(height: space.space3),
                UmbraSkeletonBox(height: space.space3),
                SizedBox(height: space.space4),
                UmbraSkeletonBox(height: tokens.sizing.inputHeight),
                SizedBox(height: space.space3),
                UmbraSkeletonBox(height: tokens.sizing.inputHeight),
                SizedBox(height: space.space3),
                UmbraSkeletonBox(height: tokens.sizing.inputHeight),
                SizedBox(height: space.space4),
                UmbraSkeletonBox(
                  height: tokens.sizing.buttonHeight,
                  width: space.space8 * 3,
                ),
              ],
            ),
          ),
          SizedBox(height: space.space5),
          FilledButton(onPressed: null, child: Text(l10n.settingsSaveProfile)),
          SizedBox(height: space.space5),
          UmbraListSkeleton(label: l10n.settingsLoading, rows: 2),
        ],
      ),
    );
  }
}

class _SettingsFailure extends StatelessWidget {
  const _SettingsFailure({required this.horizontal, required this.onRetry});

  final double horizontal;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final space = context.umbraSpace;

    return ListView(
      padding: EdgeInsets.fromLTRB(
        horizontal,
        space.space5,
        horizontal,
        space.space8,
      ),
      children: [
        UmbraEmptyState(
          icon: Icons.cloud_off_outlined,
          headline: l10n.settingsLoadError,
          actionLabel: l10n.retryLabel,
          onAction: onRetry,
        ),
      ],
    );
  }
}
