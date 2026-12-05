import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../data/onboarding_providers.dart';
import '../data/photo_picker.dart';
import '../data/time_zone_service.dart';

/// The local photo-selection failures Screen 4 distinguishes.
enum ProfilePhotoError { unsupportedType, tooLarge, picker }

/// The Profile Setup screen's declared states (Screen 4, FEAT-001, NFR-038).
class ProfileSetupState {
  const ProfileSetupState({
    this.loadingDefaults = true,
    this.locale = 'en-US',
    this.timeZone = DeviceTimeZoneService.utc,
    this.timeZoneDefaulted = false,
    this.zones = const [],
    this.photo,
    this.photoUploaded = false,
    this.photoError,
    this.pickingPhoto = false,
    this.saving = false,
    this.failure,
    this.error,
    this.photoStepFailed = false,
    this.saved = false,
  });

  final bool loadingDefaults;
  final String locale;
  final String timeZone;

  /// True when the device time zone could not be read and UTC was chosen.
  final bool timeZoneDefaulted;
  final List<String> zones;
  final PickedProfilePhoto? photo;
  final bool photoUploaded;
  final ProfilePhotoError? photoError;
  final bool pickingPhoto;
  final bool saving;
  final ApiFailure? failure;
  final Object? error;
  final bool photoStepFailed;
  final bool saved;

  ProfileSetupState copyWith({
    bool? loadingDefaults,
    String? locale,
    String? timeZone,
    bool? timeZoneDefaulted,
    List<String>? zones,
    PickedProfilePhoto? photo,
    bool? photoUploaded,
    ProfilePhotoError? photoError,
    bool? pickingPhoto,
    bool? saving,
    ApiFailure? failure,
    Object? error,
    bool? photoStepFailed,
    bool? saved,
    bool clearPhoto = false,
    bool clearPhotoError = false,
    bool clearFailure = false,
    bool clearError = false,
  }) {
    return ProfileSetupState(
      loadingDefaults: loadingDefaults ?? this.loadingDefaults,
      locale: locale ?? this.locale,
      timeZone: timeZone ?? this.timeZone,
      timeZoneDefaulted: timeZoneDefaulted ?? this.timeZoneDefaulted,
      zones: zones ?? this.zones,
      photo: clearPhoto ? null : (photo ?? this.photo),
      photoUploaded: photoUploaded ?? this.photoUploaded,
      photoError: clearPhotoError ? null : (photoError ?? this.photoError),
      pickingPhoto: pickingPhoto ?? this.pickingPhoto,
      saving: saving ?? this.saving,
      failure: clearFailure ? null : (failure ?? this.failure),
      error: clearError ? null : (error ?? this.error),
      photoStepFailed: photoStepFailed ?? this.photoStepFailed,
      saved: saved ?? this.saved,
    );
  }
}

class ProfileSetupController extends Notifier<ProfileSetupState> {
  bool _loaded = false;

  @override
  ProfileSetupState build() => const ProfileSetupState();

  Future<void> load() async {
    if (_loaded) {
      return;
    }
    _loaded = true;

    final user = ref.read(onboardingSessionProvider).user;
    final service = ref.read(timeZoneServiceProvider);
    try {
      final stored = user == null
          ? null
          : await ref.read(onboardingDraftStoreProvider).readTimeZone(user.id);
      // The server value wins over the device once the owner has confirmed a
      // zone; the default Etc/UTC is indistinguishable from "not chosen yet",
      // so it falls through to the device the same way a fresh account does.
      final recorded =
          stored ??
          (user?.timeZone == DeviceTimeZoneService.utc ? null : user?.timeZone);
      final device = recorded ?? await service.deviceTimeZone();
      if (!ref.mounted) {
        return;
      }
      state = state.copyWith(
        loadingDefaults: false,
        locale: user?.locale ?? state.locale,
        timeZone: device ?? DeviceTimeZoneService.utc,
        timeZoneDefaulted: device == null || device.isEmpty,
        zones: service.zones(),
      );
    } catch (_) {
      if (!ref.mounted) {
        return;
      }
      state = state.copyWith(
        loadingDefaults: false,
        locale: user?.locale ?? state.locale,
        timeZone: user?.timeZone ?? DeviceTimeZoneService.utc,
        timeZoneDefaulted: true,
        zones: const [DeviceTimeZoneService.utc],
      );
    }
  }

  void setLocale(String locale) {
    state = state.copyWith(locale: locale);
  }

  void setTimeZone(String timeZone) {
    state = state.copyWith(timeZone: timeZone, timeZoneDefaulted: false);
  }

  Future<void> pickPhoto() async {
    if (state.pickingPhoto) {
      return;
    }
    state = state.copyWith(pickingPhoto: true, clearPhotoError: true);
    try {
      final photo = await ref.read(profilePhotoPickerProvider).pick();
      if (!ref.mounted) {
        return;
      }
      state = state.copyWith(
        pickingPhoto: false,
        photo: photo,
        photoUploaded: false,
        clearPhotoError: true,
      );
    } on PhotoUnsupportedType {
      if (!ref.mounted) {
        return;
      }
      state = state.copyWith(
        pickingPhoto: false,
        photoError: ProfilePhotoError.unsupportedType,
      );
    } on PhotoTooLarge {
      if (!ref.mounted) {
        return;
      }
      state = state.copyWith(
        pickingPhoto: false,
        photoError: ProfilePhotoError.tooLarge,
      );
    } on PhotoPickCancelled {
      if (!ref.mounted) {
        return;
      }
      state = state.copyWith(pickingPhoto: false);
    } catch (_) {
      if (!ref.mounted) {
        return;
      }
      state = state.copyWith(
        pickingPhoto: false,
        photoError: ProfilePhotoError.picker,
      );
    }
  }

  void removePhoto() {
    state = state.copyWith(
      clearPhoto: true,
      photoUploaded: false,
      clearPhotoError: true,
    );
  }

  Future<void> save({
    required String displayName,
    bool includePhoto = true,
  }) async {
    if (state.saving) {
      return;
    }
    state = state.copyWith(
      saving: true,
      saved: false,
      photoStepFailed: false,
      clearFailure: true,
      clearError: true,
    );

    final session = ref.read(onboardingSessionProvider);
    final user = session.user;
    if (user == null) {
      state = state.copyWith(saving: false, error: StateError('No session'));
      return;
    }

    final api = ref.read(onboardingApiProvider);

    if (includePhoto && state.photo != null && !state.photoUploaded) {
      try {
        final updatedUser = await api.uploadProfilePhoto(
          bytes: state.photo!.bytes,
          filename: state.photo!.filename,
          contentType: state.photo!.contentType,
          replace: user.photoUrl != null,
        );
        await session.updateUser(updatedUser);
        if (!ref.mounted) {
          return;
        }
        state = state.copyWith(photoUploaded: true);
      } on ApiException catch (error) {
        if (!ref.mounted) {
          return;
        }
        state = state.copyWith(
          saving: false,
          failure: error.failure,
          photoStepFailed: true,
        );
        return;
      } catch (error) {
        if (!ref.mounted) {
          return;
        }
        state = state.copyWith(
          saving: false,
          error: error,
          photoStepFailed: true,
        );
        return;
      }
    }

    try {
      final updated = await api.updateProfile(
        displayName: displayName.trim(),
        locale: state.locale,
        timeZone: state.timeZone,
      );
      await ref
          .read(onboardingDraftStoreProvider)
          .writeTimeZone(user.id, state.timeZone);
      await session.updateUser(updated);
      if (!ref.mounted) {
        return;
      }
      state = state.copyWith(saving: false, saved: true);
    } on ApiException catch (error) {
      if (!ref.mounted) {
        return;
      }
      state = state.copyWith(saving: false, failure: error.failure);
    } catch (error) {
      if (!ref.mounted) {
        return;
      }
      state = state.copyWith(saving: false, error: error);
    }
  }

  /// Saves everything except a photo that failed to upload (FEAT-001: the
  /// profile still completes with a placeholder).
  Future<void> saveWithoutPhoto({required String displayName}) {
    state = state.copyWith(clearPhoto: true, photoUploaded: false);
    return save(displayName: displayName, includePhoto: false);
  }
}

final profileSetupControllerProvider =
    NotifierProvider<ProfileSetupController, ProfileSetupState>(
      ProfileSetupController.new,
    );
