import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_route.dart';
import '../../../app/theme/umbra_theme.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/profile_setup_controller.dart';
import '../data/onboarding_providers.dart';
import '../data/photo_picker.dart';
import '../data/time_zone_service.dart';
import 'widgets/onboarding_layout.dart';

/// Screen 4: the owner's display name, photo, locale, and time zone
/// (FEAT-001, NFR-038, Flow 1).
///
/// The name field and the photo preview own the screen; the locale and time
/// zone stay as a quieter grouped section below them.
class ProfileSetupScreen extends ConsumerStatefulWidget {
  const ProfileSetupScreen({super.key});

  @override
  ConsumerState<ProfileSetupScreen> createState() => _ProfileSetupScreenState();
}

class _ProfileSetupScreenState extends ConsumerState<ProfileSetupScreen> {
  final _name = TextEditingController();
  bool _touched = false;
  bool _navigated = false;

  @override
  void initState() {
    super.initState();
    _name.text = ref.read(onboardingSessionProvider).user?.displayName ?? '';
    ref.read(profileSetupControllerProvider.notifier).load();
  }

  @override
  void dispose() {
    _name.dispose();
    super.dispose();
  }

  Future<void> _pickTimeZone(ProfileSetupState state) async {
    final l10n = AppLocalizations.of(context);
    final selected = await UmbraSheet.show<String>(
      context,
      title: l10n.timeZonePickerTitle,
      child: _TimeZonePicker(zones: state.zones, current: state.timeZone),
    );
    if (selected != null && selected != state.timeZone) {
      ref.read(profileSetupControllerProvider.notifier).setTimeZone(selected);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    final state = ref.watch(profileSetupControllerProvider);
    final online = ref.watch(isOnlineProvider) ?? true;

    ref.listen<ProfileSetupState>(profileSetupControllerProvider, (
      previous,
      next,
    ) {
      if (next.saved && !_navigated) {
        _navigated = true;
        context.go(AppRoute.shadowIntro.path);
      }
    });

    final name = _name.text;
    final count = name.runes.length;
    final tooLong = count > 80;
    final empty = name.trim().isEmpty;
    final nameError = tooLong
        ? l10n.displayNameTooLong
        : (_touched && empty ? l10n.profileNameRequired : null);
    final saving = state.saving;
    final canSave = !empty && !tooLong && !saving && online;

    void save() {
      ref
          .read(profileSetupControllerProvider.notifier)
          .save(displayName: _name.text);
    }

    final photoError = switch (state.photoError) {
      ProfilePhotoError.unsupportedType => l10n.photoUnsupported,
      ProfilePhotoError.tooLarge => l10n.photoTooLarge,
      ProfilePhotoError.picker => l10n.photoPickerFailed,
      null => null,
    };

    return OnboardingLayout(
      appBar: UmbraAppBar(
        title: l10n.profileTitle,
        leading: OnboardingBackButton(fallbackPath: AppRoute.signUp.path),
      ),
      footer: UmbraButton(
        label: saving ? l10n.profileSavingLabel : l10n.profileContinue,
        expand: true,
        loading: saving,
        onPressed: canSave ? save : null,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          OnboardingStepHeader(
            title: l10n.profileHeadline,
            body: l10n.profileBody,
          ),
          SizedBox(height: spacing.space6),
          UmbraField(
            controller: _name,
            label: l10n.displayNameLabel,
            hint: l10n.displayNameHint,
            errorText: nameError,
            enabled: !saving,
            textInputAction: TextInputAction.next,
            onChanged: (_) => setState(() => _touched = true),
          ),
          SizedBox(height: spacing.space1),
          Align(
            alignment: Alignment.centerRight,
            child: Text(
              l10n.displayNameCounter(count),
              style: type.caption.copyWith(color: colors.textSecondary),
            ),
          ),
          SizedBox(height: spacing.space6),
          OnboardingFieldGroup(
            label: l10n.photoLabel,
            helper: state.photo == null ? l10n.photoEmptyNote : null,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    _PhotoPreview(
                      photo: state.photo,
                      size: sizing.buttonHeight * 1.75,
                    ),
                    SizedBox(width: spacing.space4),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          UmbraButton(
                            label: state.photo == null
                                ? l10n.photoAddAction
                                : l10n.photoChangeAction,
                            variant: UmbraButtonVariant.secondary,
                            loading: state.pickingPhoto,
                            onPressed: saving || state.pickingPhoto
                                ? null
                                : () => ref
                                      .read(
                                        profileSetupControllerProvider.notifier,
                                      )
                                      .pickPhoto(),
                          ),
                          if (state.photo != null) ...[
                            SizedBox(height: spacing.space1),
                            UmbraButton(
                              label: l10n.photoRemoveAction,
                              variant: UmbraButtonVariant.ghost,
                              onPressed: saving
                                  ? null
                                  : () => ref
                                        .read(
                                          profileSetupControllerProvider
                                              .notifier,
                                        )
                                        .removePhoto(),
                            ),
                          ],
                        ],
                      ),
                    ),
                  ],
                ),
                if (photoError != null) ...[
                  SizedBox(height: spacing.space3),
                  UmbraInlineNotice(
                    message: photoError,
                    tone: UmbraNoticeTone.danger,
                    liveRegion: true,
                  ),
                ],
              ],
            ),
          ),
          if (state.photoStepFailed) ...[
            SizedBox(height: spacing.space4),
            UmbraErrorState(
              headline: l10n.onboardingGenericError,
              body: l10n.photoUploadFailed,
              retryLabel: l10n.photoRetryAction,
              onRetry: canSave ? save : null,
            ),
            SizedBox(height: spacing.space2),
            UmbraButton(
              label: l10n.saveWithoutPhotoAction,
              variant: UmbraButtonVariant.ghost,
              expand: true,
              onPressed: canSave
                  ? () => ref
                        .read(profileSetupControllerProvider.notifier)
                        .saveWithoutPhoto(displayName: _name.text)
                  : null,
            ),
          ],
          if (!state.photoStepFailed &&
              (state.failure != null || state.error != null)) ...[
            SizedBox(height: spacing.space4),
            UmbraErrorState(
              headline: l10n.onboardingGenericError,
              body: l10n.profileSaveFailed,
              retryLabel: l10n.retryLabel,
              onRetry: canSave ? save : null,
            ),
          ],
          SizedBox(height: spacing.space6),
          if (state.loadingDefaults)
            _ProfileOptionsSkeleton(spacing: spacing, sizing: sizing)
          else ...[
            OnboardingFieldGroup(
              label: l10n.localeLabel,
              child: Wrap(
                spacing: spacing.space2,
                runSpacing: spacing.space2,
                children: [
                  _ChoicePill(
                    label: l10n.localeEnUs,
                    selected: state.locale == 'en-US',
                    onTap: saving
                        ? null
                        : () => ref
                              .read(profileSetupControllerProvider.notifier)
                              .setLocale('en-US'),
                  ),
                  _ChoicePill(
                    label: l10n.localeEnGb,
                    selected: state.locale == 'en-GB',
                    onTap: saving
                        ? null
                        : () => ref
                              .read(profileSetupControllerProvider.notifier)
                              .setLocale('en-GB'),
                  ),
                ],
              ),
            ),
            SizedBox(height: spacing.space5),
            OnboardingFieldGroup(
              label: l10n.timeZoneLabel,
              child: UmbraSurface(
                tone: UmbraSurfaceTone.secondary,
                border: true,
                child: UmbraListRow(
                  title: state.timeZone == DeviceTimeZoneService.utc
                      ? l10n.timeZoneUtcLabel
                      : state.timeZone,
                  subtitle: l10n.timeZoneHint,
                  leading: Icon(
                    Icons.public,
                    size: sizing.iconMd,
                    color: colors.textSecondary,
                  ),
                  trailing: Icon(
                    Icons.chevron_right,
                    size: sizing.iconMd,
                    color: colors.textSecondary,
                  ),
                  onTap: saving ? null : () => _pickTimeZone(state),
                ),
              ),
            ),
            if (state.timeZoneDefaulted) ...[
              SizedBox(height: spacing.space3),
              UmbraInlineNotice(
                message: l10n.timeZoneDefaulted,
                tone: UmbraNoticeTone.info,
                liveRegion: true,
              ),
            ],
          ],
        ],
      ),
    );
  }
}

class _ProfileOptionsSkeleton extends StatelessWidget {
  const _ProfileOptionsSkeleton({required this.spacing, required this.sizing});

  final UmbraSpacing spacing;
  final UmbraSizing sizing;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return Semantics(
      label: l10n.loadingLabel,
      child: ExcludeSemantics(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            UmbraSkeleton(
              width: sizing.buttonHeight * 2,
              height: spacing.space3,
            ),
            SizedBox(height: spacing.space3),
            Row(
              children: [
                UmbraSkeleton(
                  width: sizing.buttonHeight * 2,
                  height: sizing.buttonHeight,
                  borderRadius: UmbraRadii.md,
                ),
                SizedBox(width: spacing.space2),
                UmbraSkeleton(
                  width: sizing.buttonHeight * 2,
                  height: sizing.buttonHeight,
                  borderRadius: UmbraRadii.md,
                ),
              ],
            ),
            SizedBox(height: spacing.space5),
            UmbraSkeleton(
              width: sizing.buttonHeight * 2,
              height: spacing.space3,
            ),
            SizedBox(height: spacing.space3),
            UmbraSkeleton(
              height: sizing.inputHeight,
              borderRadius: UmbraRadii.md,
            ),
          ],
        ),
      ),
    );
  }
}

class _PhotoPreview extends StatelessWidget {
  const _PhotoPreview({required this.photo, required this.size});

  final PickedProfilePhoto? photo;
  final double size;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final sizing = context.umbraSize;

    final placeholder = DecoratedBox(
      decoration: BoxDecoration(
        color: colors.surfaceSecondary,
        shape: BoxShape.circle,
      ),
      child: Icon(
        Icons.person_outline,
        size: sizing.iconLg,
        color: colors.ink300,
      ),
    );

    return Semantics(
      image: true,
      label: l10n.photoLabel,
      child: ExcludeSemantics(
        child: ClipOval(
          child: SizedBox(
            width: size,
            height: size,
            child: photo == null
                ? placeholder
                : Image.memory(photo!.bytes, fit: BoxFit.cover),
          ),
        ),
      ),
    );
  }
}

class _ChoicePill extends StatelessWidget {
  const _ChoicePill({
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final bool selected;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    return Semantics(
      button: true,
      selected: selected,
      child: ConstrainedBox(
        constraints: BoxConstraints(minHeight: sizing.buttonHeight),
        child: UmbraSurface(
          tone: selected ? UmbraSurfaceTone.secondary : UmbraSurfaceTone.canvas,
          border: true,
          onTap: onTap,
          padding: EdgeInsets.symmetric(
            horizontal: spacing.space4,
            vertical: spacing.space3,
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              if (selected) ...[
                Icon(
                  Icons.check_circle,
                  size: sizing.iconSm,
                  color: colors.dusk700,
                ),
                SizedBox(width: spacing.space2),
              ],
              Flexible(
                child: Text(
                  label,
                  style: type.label.copyWith(
                    color: selected ? colors.textPrimary : colors.textSecondary,
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _TimeZonePicker extends StatefulWidget {
  const _TimeZonePicker({required this.zones, required this.current});

  final List<String> zones;
  final String current;

  @override
  State<_TimeZonePicker> createState() => _TimeZonePickerState();
}

class _TimeZonePickerState extends State<_TimeZonePicker> {
  final _search = TextEditingController();
  String _query = '';

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    final matches = _query.isEmpty
        ? widget.zones
        : widget.zones
              .where(
                (zone) => zone.toLowerCase().contains(_query.toLowerCase()),
              )
              .toList();

    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        UmbraField(
          controller: _search,
          hint: l10n.timeZoneSearchHint,
          onChanged: (value) => setState(() => _query = value.trim()),
          suffixIcon: Icon(
            Icons.search,
            size: context.umbraSize.iconMd,
            color: colors.textSecondary,
          ),
        ),
        SizedBox(height: spacing.space3),
        if (matches.isEmpty)
          Padding(
            padding: EdgeInsets.symmetric(vertical: spacing.space5),
            child: Text(
              l10n.timeZoneNoResults,
              textAlign: TextAlign.center,
              style: type.body.copyWith(color: colors.textSecondary),
            ),
          )
        else
          ConstrainedBox(
            constraints: BoxConstraints(maxHeight: spacing.space8 * 6),
            child: ListView.separated(
              shrinkWrap: true,
              itemCount: matches.length,
              separatorBuilder: (context, index) =>
                  Divider(height: spacing.space1, color: colors.border),
              itemBuilder: (context, index) {
                final zone = matches[index];
                final selected = zone == widget.current;
                return UmbraListRow(
                  title: zone == DeviceTimeZoneService.utc
                      ? l10n.timeZoneUtcLabel
                      : zone,
                  trailing: selected
                      ? Icon(
                          Icons.check,
                          size: context.umbraSize.iconMd,
                          color: colors.dusk700,
                        )
                      : null,
                  onTap: () => Navigator.of(context).pop(zone),
                );
              },
            ),
          ),
      ],
    );
  }
}
