import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../data/onboarding_providers.dart';

/// The preview card's declared states (Screen 5, FEAT-013).
sealed class ShadowPreviewState {
  const ShadowPreviewState();
}

final class ShadowPreviewLoading extends ShadowPreviewState {
  const ShadowPreviewLoading();
}

final class ShadowPreviewReady extends ShadowPreviewState {
  const ShadowPreviewReady({
    required this.text,
    required this.generated,
    this.modelVersion,
  });

  final String text;
  final bool generated;
  final String? modelVersion;
}

final class ShadowPreviewUnavailable extends ShadowPreviewState {
  const ShadowPreviewUnavailable({required this.tone});

  final String tone;
}

/// The Shadow Introduction screen's declared states (Screen 5).
class ShadowIntroState {
  const ShadowIntroState({
    this.loadingShadow = true,
    this.name = '',
    this.tone = 'plain',
    this.preview = const ShadowPreviewLoading(),
    this.saving = false,
    this.settingsUnavailable = false,
    this.failure,
    this.error,
    this.saved = false,
  });

  final bool loadingShadow;
  final String name;
  final String tone;
  final ShadowPreviewState preview;
  final bool saving;

  /// True when the current shadow could not be read; the screen still offers
  /// its defaults so the owner can finish onboarding.
  final bool settingsUnavailable;
  final ApiFailure? failure;
  final Object? error;
  final bool saved;

  ShadowIntroState copyWith({
    bool? loadingShadow,
    String? name,
    String? tone,
    ShadowPreviewState? preview,
    bool? saving,
    bool? settingsUnavailable,
    ApiFailure? failure,
    Object? error,
    bool? saved,
    bool clearFailure = false,
    bool clearError = false,
  }) {
    return ShadowIntroState(
      loadingShadow: loadingShadow ?? this.loadingShadow,
      name: name ?? this.name,
      tone: tone ?? this.tone,
      preview: preview ?? this.preview,
      saving: saving ?? this.saving,
      settingsUnavailable: settingsUnavailable ?? this.settingsUnavailable,
      failure: clearFailure ? null : (failure ?? this.failure),
      error: clearError ? null : (error ?? this.error),
      saved: saved ?? this.saved,
    );
  }
}

class ShadowIntroController extends Notifier<ShadowIntroState> {
  static const _previewDelay = Duration(milliseconds: 300);
  static const defaultName = 'Your shadow';

  Timer? _previewTimer;
  bool _loaded = false;
  int _previewGeneration = 0;

  @override
  ShadowIntroState build() {
    ref.onDispose(() => _previewTimer?.cancel());
    return const ShadowIntroState();
  }

  Future<void> load() async {
    if (_loaded) {
      return;
    }
    _loaded = true;

    try {
      final shadow = await ref.read(onboardingApiProvider).currentShadow();
      if (!ref.mounted) {
        return;
      }
      state = state.copyWith(
        loadingShadow: false,
        name: shadow.name == defaultName ? '' : shadow.name,
        tone: shadow.tone,
        preview: const ShadowPreviewLoading(),
      );
      await _fetchPreview(shadow.tone);
    } catch (_) {
      if (!ref.mounted) {
        return;
      }
      state = state.copyWith(loadingShadow: false, settingsUnavailable: true);
      await _fetchPreview(state.tone);
    }
  }

  void setName(String name) {
    state = state.copyWith(name: name);
  }

  void setTone(String tone) {
    if (tone == state.tone) {
      return;
    }
    state = state.copyWith(tone: tone, preview: const ShadowPreviewLoading());
    _previewTimer?.cancel();
    _previewTimer = Timer(_previewDelay, () => _fetchPreview(tone));
  }

  Future<void> retryPreview() async {
    state = state.copyWith(preview: const ShadowPreviewLoading());
    await _fetchPreview(state.tone);
  }

  Future<void> _fetchPreview(String tone) async {
    final generation = ++_previewGeneration;
    try {
      final preview = await ref.read(onboardingApiProvider).previewShadow(tone);
      if (!ref.mounted || generation != _previewGeneration) {
        return;
      }
      state = state.copyWith(
        preview: ShadowPreviewReady(
          text: preview.text,
          generated: preview.generated,
          modelVersion: preview.modelVersion,
        ),
      );
    } catch (_) {
      if (!ref.mounted || generation != _previewGeneration) {
        return;
      }
      state = state.copyWith(preview: ShadowPreviewUnavailable(tone: tone));
    }
  }

  Future<void> save({required String name}) async {
    if (state.saving) {
      return;
    }
    state = state.copyWith(
      saving: true,
      saved: false,
      clearFailure: true,
      clearError: true,
    );
    try {
      await ref
          .read(onboardingApiProvider)
          .updateShadow(name: name.trim(), tone: state.tone);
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
}

final shadowIntroControllerProvider =
    NotifierProvider<ShadowIntroController, ShadowIntroState>(
      ShadowIntroController.new,
    );
