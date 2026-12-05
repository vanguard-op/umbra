import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_route.dart';
import '../../../app/theme/umbra_theme.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/profile_setup_controller.dart';
import '../data/onboarding_providers.dart';
import 'widgets/onboarding_layout.dart';

/// Screen 4: Profile Setup.
///
/// The display name and the photo preview own the first view; locale and time
/// zone stay quieter (FEAT-001, NFR-038, Screen 4).
class ProfileSetupScreen extends ConsumerStatefulWidget {
  const ProfileSetupScreen({super.key});

  @override
  ConsumerState<ProfileSetupScreen> createState() => _ProfileSetupScreenState();
}

class _ProfileSetupScreenState extends ConsumerState<ProfileSetupScreen> {
  static const _defaultDisplayName = 'New owner';

  late final TextEditingController _name;
  bool _nameTouched = false;

  @override
  void initState() {
    super.initState();
    final user = ref.read(onboardingSessionProvider).user;
    final initial = user?.displayName ?? '';
    _name = TextEditingController(
      text: initial == _defaultDisplayName ? '' : initial,
    );
    ref.read(profileSetupControllerProvider.notifier).load();
  }

  @override
  void dispose() {
    _name.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final state = ref.watch(profileSetupControllerProvider);
    final online = ref.watch(isOnlineProvider) != false;
    final name = _name.text.trim();
    final nameLength = _name.text.characters.length;
    final nameTooLong = nameLength > 80;
    final nameValid = name.isNotEmpty && !nameTooLong;
    final busy = state.saving;

    ref.listen(profileSetupControllerProvider, (previous, next) {
      if (next.saved) {
        context.go(AppRoute.shadowIntro.path);
      }
    });

    final photoError = _photoErrorText(l10n, state);
    final failure = state.failure;

    return OnboardingScaffold(
      title: l10n.profileTitle,
      maxWidth: tokens.spacing.space8 * 14,
      onBack: () => context.go(AppRoute.home.path),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (!online) ...[
            const OnboardingOfflineNotice(),
            SizedBox(height: tokens.spacing.space5),
          ],
          OnboardingHeading(
            headline: l10n.profileHeadline,
            body: l10n.profileBody,
          ),
          SizedBox(height: tokens.spacing.space7),
          _ProfileBody(
            state: state,
            nameController: _name,
            nameLength: nameLength,
            nameTooLong: nameTooLong,
            showNameError: _nameTouched && !nameValid,
            onNameChanged: () {
              setState(() => _nameTouched = true);
            },
            onPickPhoto: busy
                ? null
                : () => ref
                      .read(profileSetupControllerProvider.notifier)
                      .pickPhoto(),
            onRemovePhoto: busy
                ? null
                : () => ref
                      .read(profileSetupControllerProvider.notifier)
                      .removePhoto(),
            onLocaleChanged: (locale) {
              if (locale != null) {
                ref
                    .read(profileSetupControllerProvider.notifier)
                    .setLocale(locale);
              }
            },
            onTimeZoneTap: busy || state.loadingDefaults
                ? null
                : () => _pickTimeZone(state),
          ),
          if (photoError != null) ...[
            SizedBox(height: tokens.spacing.space4),
            OnboardingError(
              message: photoError,
              onRetry: busy
                  ? null
                  : () => ref
                        .read(profileSetupControllerProvider.notifier)
                        .pickPhoto(),
            ),
          ],
          if (failure != null) ...[
            SizedBox(height: tokens.spacing.space4),
            OnboardingError(
              message: state.photoStepFailed
                  ? l10n.photoUploadFailed
                  : (failure.detail ?? l10n.profileSaveFailed),
              onRetry: busy ? null : _save,
              actionLabel: state.photoStepFailed
                  ? l10n.saveWithoutPhotoAction
                  : null,
              onAction: state.photoStepFailed
                  ? () => ref
                        .read(profileSetupControllerProvider.notifier)
                        .saveWithoutPhoto(displayName: _name.text)
                  : null,
            ),
          ] else if (state.error != null) ...[
            SizedBox(height: tokens.spacing.space4),
            OnboardingError(
              message: l10n.profileSaveFailed,
              onRetry: busy ? null : _save,
            ),
          ],
          SizedBox(height: tokens.spacing.space6),
          OnboardingPrimaryButton(
            label: l10n.profileContinue,
            busy: busy,
            busyLabel: l10n.profileSavingLabel,
            onPressed:
                !online ||
                    !nameValid ||
                    state.loadingDefaults ||
                    state.pickingPhoto
                ? null
                : _save,
          ),
        ],
      ),
    );
  }

  void _save() {
    final name = _name.text.trim();
    if (name.isEmpty || _name.text.characters.length > 80) {
      setState(() => _nameTouched = true);
      return;
    }
    ref.read(profileSetupControllerProvider.notifier).save(displayName: name);
  }

  String? _photoErrorText(AppLocalizations l10n, ProfileSetupState state) {
    return switch (state.photoError) {
      ProfilePhotoError.unsupportedType => l10n.photoUnsupported,
      ProfilePhotoError.tooLarge => l10n.photoTooLarge,
      ProfilePhotoError.picker => l10n.photoPickerFailed,
      null => null,
    };
  }

  Future<void> _pickTimeZone(ProfileSetupState state) async {
    final selected = await showTimeZonePicker(
      context,
      zones: state.zones,
      selected: state.timeZone,
    );
    if (selected == null || !mounted) {
      return;
    }
    ref.read(profileSetupControllerProvider.notifier).setTimeZone(selected);
  }
}

class _ProfileBody extends StatelessWidget {
  const _ProfileBody({
    required this.state,
    required this.nameController,
    required this.nameLength,
    required this.nameTooLong,
    required this.showNameError,
    required this.onNameChanged,
    required this.onPickPhoto,
    required this.onRemovePhoto,
    required this.onLocaleChanged,
    required this.onTimeZoneTap,
  });

  final ProfileSetupState state;
  final TextEditingController nameController;
  final int nameLength;
  final bool nameTooLong;
  final bool showNameError;
  final VoidCallback onNameChanged;
  final VoidCallback? onPickPhoto;
  final VoidCallback? onRemovePhoto;
  final ValueChanged<String?> onLocaleChanged;
  final VoidCallback? onTimeZoneTap;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final width = MediaQuery.sizeOf(context).width;
    final deviceClass = umbraDeviceClassForWidth(width);

    final photo = _PhotoCard(
      state: state,
      onPickPhoto: onPickPhoto,
      onRemovePhoto: onRemovePhoto,
    );
    final fields = _ProfileFields(
      state: state,
      nameController: nameController,
      nameLength: nameLength,
      nameTooLong: nameTooLong,
      showNameError: showNameError,
      onNameChanged: onNameChanged,
      onLocaleChanged: onLocaleChanged,
      onTimeZoneTap: onTimeZoneTap,
    );

    if (deviceClass == UmbraDeviceClass.mobile) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          photo,
          SizedBox(height: tokens.spacing.space5),
          fields,
        ],
      );
    }

    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        SizedBox(width: tokens.spacing.space8 * 3.75, child: photo),
        SizedBox(width: tokens.spacing.space5),
        Expanded(child: fields),
      ],
    );
  }
}

class _PhotoCard extends StatelessWidget {
  const _PhotoCard({
    required this.state,
    required this.onPickPhoto,
    required this.onRemovePhoto,
  });

  final ProfileSetupState state;
  final VoidCallback? onPickPhoto;
  final VoidCallback? onRemovePhoto;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final photo = state.photo;
    final size = tokens.spacing.space8 * 1.75;

    return OnboardingCard(
      child: Column(
        children: [
          Semantics(
            image: true,
            label: l10n.photoLabel,
            child: ClipOval(
              child: SizedBox(
                width: size,
                height: size,
                child: photo == null
                    ? DecoratedBox(
                        decoration: BoxDecoration(
                          color: colors.surface,
                          border: Border.all(color: colors.border),
                        ),
                        child: Icon(
                          Icons.person_outline,
                          size: size / 2,
                          color: colors.textSecondary,
                        ),
                      )
                    : Image.memory(
                        photo.bytes,
                        fit: BoxFit.cover,
                        gaplessPlayback: true,
                      ),
              ),
            ),
          ),
          SizedBox(height: tokens.spacing.space4),
          OutlinedButton.icon(
            onPressed: state.pickingPhoto ? null : onPickPhoto,
            icon: state.pickingPhoto
                ? SizedBox(
                    width: tokens.sizing.iconSm,
                    height: tokens.sizing.iconSm,
                    child: const CircularProgressIndicator(),
                  )
                : Icon(Icons.photo_camera_outlined, size: tokens.sizing.iconMd),
            label: Text(
              photo == null ? l10n.photoAddAction : l10n.photoChangeAction,
            ),
          ),
          if (photo != null)
            TextButton(
              onPressed: state.saving ? null : onRemovePhoto,
              style: TextButton.styleFrom(
                minimumSize: Size(0, tokens.sizing.buttonHeight),
              ),
              child: Text(l10n.photoRemoveAction),
            ),
          if (photo == null) ...[
            SizedBox(height: tokens.spacing.space2),
            Text(
              l10n.photoEmptyNote,
              textAlign: TextAlign.center,
              style: tokens.typography.caption.copyWith(
                color: colors.textSecondary,
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _ProfileFields extends StatelessWidget {
  const _ProfileFields({
    required this.state,
    required this.nameController,
    required this.nameLength,
    required this.nameTooLong,
    required this.showNameError,
    required this.onNameChanged,
    required this.onLocaleChanged,
    required this.onTimeZoneTap,
  });

  final ProfileSetupState state;
  final TextEditingController nameController;
  final int nameLength;
  final bool nameTooLong;
  final bool showNameError;
  final VoidCallback onNameChanged;
  final ValueChanged<String?> onLocaleChanged;
  final VoidCallback? onTimeZoneTap;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;

    return OnboardingCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          OnboardingField(
            label: l10n.displayNameLabel,
            error: showNameError
                ? (nameTooLong
                      ? l10n.displayNameTooLong
                      : l10n.profileNameRequired)
                : null,
            helper: nameLength >= 70 && !nameTooLong
                ? l10n.displayNameCounter(nameLength)
                : null,
            trailing: nameLength > 80
                ? Text(
                    l10n.displayNameCounter(nameLength),
                    style: tokens.typography.caption.copyWith(
                      color: tokens.colors.crimson700,
                    ),
                  )
                : null,
            child: TextField(
              controller: nameController,
              enabled: !state.saving,
              textInputAction: TextInputAction.next,
              maxLines: 1,
              decoration: InputDecoration(hintText: l10n.displayNameHint),
              onChanged: (_) => onNameChanged(),
            ),
          ),
          SizedBox(height: tokens.spacing.space5),
          OnboardingField(
            label: l10n.localeLabel,
            child: DropdownButtonFormField<String>(
              key: ValueKey('locale-${state.locale}'),
              initialValue: state.locale,
              isExpanded: true,
              decoration: const InputDecoration(),
              items: [
                DropdownMenuItem(value: 'en-US', child: Text(l10n.localeEnUs)),
                DropdownMenuItem(value: 'en-GB', child: Text(l10n.localeEnGb)),
              ],
              onChanged: state.saving ? null : onLocaleChanged,
            ),
          ),
          SizedBox(height: tokens.spacing.space5),
          OnboardingField(
            label: l10n.timeZoneLabel,
            helper: state.timeZoneDefaulted
                ? l10n.timeZoneDefaulted
                : l10n.timeZoneHint,
            child: _TimeZoneField(
              timeZone: state.timeZone,
              loading: state.loadingDefaults,
              onTap: onTimeZoneTap,
            ),
          ),
        ],
      ),
    );
  }
}

class _TimeZoneField extends StatelessWidget {
  const _TimeZoneField({
    required this.timeZone,
    required this.loading,
    required this.onTap,
  });

  final String timeZone;
  final bool loading;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final inputs = tokens.inputs;
    final label = timeZone == 'Etc/UTC' ? l10n.timeZoneUtcLabel : timeZone;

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
          onTap: loading ? null : onTap,
          child: SizedBox(
            height: inputs.height,
            child: Padding(
              padding: EdgeInsets.symmetric(horizontal: tokens.spacing.space4),
              child: Row(
                children: [
                  Expanded(
                    child: Text(
                      label,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: tokens.typography.body.copyWith(
                        color: loading
                            ? inputs.disabled.textColor
                            : inputs.defaultState.textColor,
                      ),
                    ),
                  ),
                  if (loading)
                    SizedBox(
                      width: tokens.sizing.iconSm,
                      height: tokens.sizing.iconSm,
                      child: const CircularProgressIndicator(),
                    )
                  else
                    Icon(
                      Icons.expand_more,
                      size: tokens.sizing.iconMd,
                      color: tokens.colors.textSecondary,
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

/// Opens the searchable IANA picker; a sheet on phones and a dialog on wider
/// screens (branding.md responsive posture).
Future<String?> showTimeZonePicker(
  BuildContext context, {
  required List<String> zones,
  required String selected,
}) {
  final width = MediaQuery.sizeOf(context).width;
  final compact = umbraDeviceClassForWidth(width) == UmbraDeviceClass.mobile;
  final content = _TimeZonePickerContent(zones: zones, selected: selected);

  if (compact) {
    return showModalBottomSheet<String>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      builder: (context) {
        return Padding(
          padding: EdgeInsets.only(
            bottom: MediaQuery.viewInsetsOf(context).bottom,
          ),
          child: SizedBox(
            height: MediaQuery.sizeOf(context).height * 0.86,
            child: content,
          ),
        );
      },
    );
  }

  return showDialog<String>(
    context: context,
    builder: (context) {
      return Dialog(
        clipBehavior: Clip.antiAlias,
        child: SizedBox(
          width: MediaQuery.sizeOf(context).width * 0.45,
          height: MediaQuery.sizeOf(context).height * 0.75,
          child: content,
        ),
      );
    },
  );
}

class _TimeZonePickerContent extends StatefulWidget {
  const _TimeZonePickerContent({required this.zones, required this.selected});

  final List<String> zones;
  final String selected;

  @override
  State<_TimeZonePickerContent> createState() => _TimeZonePickerContentState();
}

class _TimeZonePickerContentState extends State<_TimeZonePickerContent> {
  late final TextEditingController _search;
  late List<String> _filtered;

  @override
  void initState() {
    super.initState();
    _search = TextEditingController();
    _filtered = widget.zones;
  }

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  void _filter(String value) {
    final query = value.trim().toLowerCase().replaceAll(' ', '_');
    setState(() {
      _filtered = query.isEmpty
          ? widget.zones
          : widget.zones
                .where((zone) => zone.toLowerCase().contains(query))
                .toList(growable: false);
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;

    return Material(
      color: colors.surface,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Padding(
            padding: EdgeInsets.fromLTRB(
              tokens.spacing.space5,
              tokens.spacing.space5,
              tokens.spacing.space5,
              tokens.spacing.space3,
            ),
            child: Row(
              children: [
                Expanded(
                  child: Semantics(
                    header: true,
                    child: Text(
                      l10n.timeZonePickerTitle,
                      style: tokens.typography.heading2.copyWith(
                        color: colors.textPrimary,
                      ),
                    ),
                  ),
                ),
                IconButton(
                  tooltip: l10n.backLabel,
                  onPressed: () => Navigator.of(context).pop(),
                  icon: const Icon(Icons.close),
                ),
              ],
            ),
          ),
          Padding(
            padding: EdgeInsets.symmetric(horizontal: tokens.spacing.space5),
            child: TextField(
              controller: _search,
              autofocus: true,
              decoration: InputDecoration(
                hintText: l10n.timeZoneSearchHint,
                prefixIcon: const Icon(Icons.search),
              ),
              onChanged: _filter,
            ),
          ),
          SizedBox(height: tokens.spacing.space3),
          Expanded(
            child: _filtered.isEmpty
                ? Center(
                    child: Padding(
                      padding: EdgeInsets.all(tokens.spacing.space5),
                      child: Text(
                        l10n.timeZoneNoResults,
                        textAlign: TextAlign.center,
                        style: tokens.typography.body.copyWith(
                          color: colors.textSecondary,
                        ),
                      ),
                    ),
                  )
                : ListView.builder(
                    itemCount: _filtered.length,
                    itemBuilder: (context, index) {
                      final zone = _filtered[index];
                      final selected = zone == widget.selected;
                      return ListTile(
                        title: Text(
                          zone == 'Etc/UTC' ? l10n.timeZoneUtcLabel : zone,
                        ),
                        trailing: selected
                            ? Icon(Icons.check, color: colors.dusk700)
                            : null,
                        selected: selected,
                        onTap: () => Navigator.of(context).pop(zone),
                      );
                    },
                  ),
          ),
        ],
      ),
    );
  }
}
