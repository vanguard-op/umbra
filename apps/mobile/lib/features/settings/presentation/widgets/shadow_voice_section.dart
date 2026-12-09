import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../controllers/settings_controller.dart';
import '../../data/voice_format.dart';
import '../../data/voice_models.dart';
import 'voice_controls.dart';

/// Screen 18's Shadow voice section (FEAT-013, C-001 revision 16).
///
/// It holds the tone preset and the three adjustments, previews a written or
/// generated sample beside them, and saves all four together. Every declared
/// state is composed here: loading, error, saving, saved, save failure, offline,
/// and the preview's Model unavailable state.
class ShadowVoiceSection extends ConsumerStatefulWidget {
  const ShadowVoiceSection({
    super.key,
    required this.voice,
    required this.loading,
    required this.failed,
    required this.offline,
  });

  final VoiceSettings? voice;
  final bool loading;
  final bool failed;
  final bool offline;

  @override
  ConsumerState<ShadowVoiceSection> createState() => _ShadowVoiceSectionState();
}

class _ShadowVoiceSectionState extends ConsumerState<ShadowVoiceSection> {
  late VoiceSettings _voice;
  VoicePreviewState _preview = const VoicePreviewState.loading();
  bool _seeded = false;
  bool _dirty = false;
  bool _saving = false;
  bool _saved = false;
  bool _saveFailed = false;
  int _previewRequest = 0;

  @override
  void initState() {
    super.initState();
    _voice = widget.voice ?? VoiceSettings.defaults;
    _seedAndPreview();
  }

  @override
  void didUpdateWidget(ShadowVoiceSection oldWidget) {
    super.didUpdateWidget(oldWidget);
    final next = widget.voice;
    if (next == null) {
      return;
    }
    if (!_seeded) {
      _voice = next;
      _seedAndPreview();
      return;
    }
    // A saved read replaces the choices only when the owner has no unsaved
    // selection, so a background refresh never discards an edit.
    if (!_dirty && next != _voice) {
      _voice = next;
      _seedAndPreview();
    }
  }

  void _seedAndPreview() {
    _seeded = true;
    _requestPreview();
  }

  void _change(VoiceSettings next) {
    setState(() {
      _voice = next;
      _dirty = true;
      _saved = false;
      _saveFailed = false;
    });
    _requestPreview();
  }

  /// Asks for the generated sample for the selected preset and falls back to
  /// the written example when nothing was generated (FEAT-013).
  Future<void> _requestPreview() async {
    final request = ++_previewRequest;
    setState(() => _preview = const VoicePreviewState.loading());
    final generated = await ref
        .read(settingsControllerProvider.notifier)
        .previewVoice(_voice);
    if (!mounted || request != _previewRequest) {
      return;
    }
    final l10n = AppLocalizations.of(context);
    setState(() {
      _preview = generated != null && generated.usable
          ? VoicePreviewState.ready(text: generated.text, generated: true)
          : VoicePreviewState.ready(
              text: composeVoiceSample(l10n, _voice),
              generated: false,
            );
    });
  }

  Future<void> _save() async {
    if (_saving) {
      return;
    }
    setState(() {
      _saving = true;
      _saved = false;
      _saveFailed = false;
    });
    final result = await ref
        .read(settingsControllerProvider.notifier)
        .saveVoice(_voice);
    if (!mounted) {
      return;
    }
    setState(() {
      _saving = false;
      _saved = result.status == SettingsWriteStatus.success;
      _saveFailed = result.status == SettingsWriteStatus.failure;
      if (_saved) {
        _dirty = false;
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final spacing = context.umbraSpace;
    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(spacing.space4),
      child: widget.loading && widget.voice == null
          ? const _VoiceSkeleton()
          : _content(context),
    );
  }

  Widget _content(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    if (widget.failed && widget.voice == null) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _heading(context, l10n),
          SizedBox(height: spacing.space3),
          UmbraErrorState(
            headline: l10n.settingsVoiceHeading,
            body: l10n.settingsVoiceLoadError,
            retryLabel: l10n.retryLabel,
            onRetry: () =>
                ref.read(settingsControllerProvider.notifier).retryVoice(),
          ),
        ],
      );
    }

    final canSave = !widget.offline && !_saving;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _heading(context, l10n),
        SizedBox(height: spacing.space1),
        Text(
          l10n.settingsVoiceIntro,
          style: type.body.copyWith(color: colors.textSecondary),
        ),
        if (widget.failed) ...[
          SizedBox(height: spacing.space3),
          UmbraInlineNotice(
            message: l10n.settingsVoiceLoadError,
            tone: UmbraNoticeTone.warning,
            actionLabel: l10n.retryLabel,
            onAction: () =>
                ref.read(settingsControllerProvider.notifier).retryVoice(),
            liveRegion: true,
          ),
        ],
        SizedBox(height: spacing.space4),
        VoiceControls(voice: _voice, enabled: !_saving, onChanged: _change),
        SizedBox(height: spacing.space4),
        VoicePreviewCard(state: _preview),
        if (_saved) ...[
          SizedBox(height: spacing.space3),
          UmbraInlineNotice(
            message: l10n.settingsVoiceSaved,
            tone: UmbraNoticeTone.success,
            liveRegion: true,
          ),
        ],
        if (_saveFailed) ...[
          SizedBox(height: spacing.space3),
          UmbraInlineNotice(
            message: l10n.settingsVoiceSaveError,
            tone: UmbraNoticeTone.danger,
            liveRegion: true,
          ),
        ],
        if (widget.offline) ...[
          SizedBox(height: spacing.space3),
          Text(
            l10n.settingsVoiceOffline,
            style: type.caption.copyWith(color: colors.textSecondary),
          ),
        ],
        SizedBox(height: spacing.space4),
        UmbraButton(
          label: _saving ? l10n.settingsVoiceSaving : l10n.settingsVoiceSave,
          expand: true,
          loading: _saving,
          onPressed: canSave ? _save : null,
        ),
      ],
    );
  }

  Widget _heading(BuildContext context, AppLocalizations l10n) {
    return Text(
      l10n.settingsVoiceHeading,
      style: context.umbraType.heading1.copyWith(
        color: context.umbraColors.textPrimary,
      ),
    );
  }
}

class _VoiceSkeleton extends StatelessWidget {
  const _VoiceSkeleton();

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    return Semantics(
      container: true,
      label: l10n.settingsVoiceLoading,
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
                height: spacing.space3,
                width: spacing.space8,
                borderRadius: UmbraRadii.sm,
              ),
              SizedBox(height: spacing.space2),
              UmbraSkeleton(
                height: context.umbraSize.buttonHeight,
                borderRadius: UmbraRadii.full,
              ),
              SizedBox(height: spacing.space3),
            ],
            UmbraSkeleton(
              height: context.umbraSize.buttonHeight,
              borderRadius: UmbraRadii.md,
            ),
          ],
        ),
      ),
    );
  }
}
