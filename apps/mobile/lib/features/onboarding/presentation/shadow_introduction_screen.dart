import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_route.dart';
import '../../../app/theme/umbra_theme.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/widgets/umbra_state_views.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/shadow_intro_controller.dart';
import 'widgets/onboarding_layout.dart';

/// Screen 5: Shadow Introduction.
///
/// The preview sits beside the tone choice, and the name card illustration sits
/// above the name field (FEAT-002, FEAT-013, Screen 5).
class ShadowIntroductionScreen extends ConsumerStatefulWidget {
  const ShadowIntroductionScreen({super.key});

  @override
  ConsumerState<ShadowIntroductionScreen> createState() =>
      _ShadowIntroductionScreenState();
}

class _ShadowIntroductionScreenState
    extends ConsumerState<ShadowIntroductionScreen> {
  late final TextEditingController _name;
  bool _nameTouched = false;

  @override
  void initState() {
    super.initState();
    _name = TextEditingController();
    ref.read(shadowIntroControllerProvider.notifier).load();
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
    final state = ref.watch(shadowIntroControllerProvider);
    final online = ref.watch(isOnlineProvider) != false;
    final name = _name.text.trim();
    final nameLength = _name.text.characters.length;
    final nameTooLong = nameLength > 40;
    final nameValid = name.isNotEmpty && !nameTooLong;
    final busy = state.saving;

    ref.listen(shadowIntroControllerProvider, (previous, next) {
      if (_name.text.isEmpty && next.name.isNotEmpty) {
        _name.text = next.name;
      }
      if (next.saved) {
        context.go(AppRoute.home.path);
      }
    });

    return OnboardingScaffold(
      title: l10n.shadowTitle,
      maxWidth: tokens.spacing.space8 * 14,
      onBack: () => context.go(AppRoute.profile.path),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (!online) ...[
            const OnboardingOfflineNotice(),
            SizedBox(height: tokens.spacing.space5),
          ],
          OnboardingHeading(
            headline: l10n.shadowHeadline,
            body: l10n.shadowBody,
          ),
          SizedBox(height: tokens.spacing.space5),
          if (state.settingsUnavailable) ...[
            OnboardingNotice(
              message: l10n.shadowSettingsFailed,
              icon: Icons.cloud_off_outlined,
            ),
            SizedBox(height: tokens.spacing.space4),
          ],
          _ShadowBody(
            state: state,
            nameController: _name,
            nameLength: nameLength,
            nameTooLong: nameTooLong,
            showNameError: _nameTouched && !nameValid,
            onNameChanged: (value) {
              ref.read(shadowIntroControllerProvider.notifier).setName(value);
              setState(() => _nameTouched = true);
            },
            onToneChanged: (tone) {
              if (tone != null) {
                ref.read(shadowIntroControllerProvider.notifier).setTone(tone);
              }
            },
            onRetryPreview: () =>
                ref.read(shadowIntroControllerProvider.notifier).retryPreview(),
          ),
          if (state.failure != null) ...[
            SizedBox(height: tokens.spacing.space4),
            OnboardingError(
              message: state.failure?.detail ?? l10n.shadowSaveFailed,
              onRetry: busy ? null : _save,
            ),
          ] else if (state.error != null) ...[
            SizedBox(height: tokens.spacing.space4),
            OnboardingError(
              message: l10n.shadowSaveFailed,
              onRetry: busy ? null : _save,
            ),
          ],
          SizedBox(height: tokens.spacing.space6),
          OnboardingPrimaryButton(
            label: l10n.shadowContinue,
            busy: busy,
            busyLabel: l10n.shadowSavingLabel,
            onPressed: !online || !nameValid || state.loadingShadow
                ? null
                : _save,
          ),
        ],
      ),
    );
  }

  void _save() {
    final name = _name.text.trim();
    if (name.isEmpty || _name.text.characters.length > 40) {
      setState(() => _nameTouched = true);
      return;
    }
    ref.read(shadowIntroControllerProvider.notifier).save(name: name);
  }
}

class _ShadowBody extends StatelessWidget {
  const _ShadowBody({
    required this.state,
    required this.nameController,
    required this.nameLength,
    required this.nameTooLong,
    required this.showNameError,
    required this.onNameChanged,
    required this.onToneChanged,
    required this.onRetryPreview,
  });

  final ShadowIntroState state;
  final TextEditingController nameController;
  final int nameLength;
  final bool nameTooLong;
  final bool showNameError;
  final ValueChanged<String> onNameChanged;
  final ValueChanged<String?> onToneChanged;
  final VoidCallback onRetryPreview;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final width = MediaQuery.sizeOf(context).width;
    final compact = umbraDeviceClassForWidth(width) == UmbraDeviceClass.mobile;

    final illustration = _NameCard(compact: compact);
    final name = _NameFieldCard(
      state: state,
      nameController: nameController,
      nameLength: nameLength,
      nameTooLong: nameTooLong,
      showNameError: showNameError,
      onNameChanged: onNameChanged,
    );
    final tone = _ToneCard(state: state, onToneChanged: onToneChanged);
    final preview = _PreviewCard(state: state, onRetry: onRetryPreview);

    if (compact) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          illustration,
          SizedBox(height: tokens.spacing.space5),
          name,
          SizedBox(height: tokens.spacing.space5),
          tone,
          SizedBox(height: tokens.spacing.space5),
          preview,
        ],
      );
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(flex: 3, child: illustration),
            SizedBox(width: tokens.spacing.space5),
            Expanded(flex: 4, child: name),
          ],
        ),
        SizedBox(height: tokens.spacing.space5),
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(flex: 3, child: tone),
            SizedBox(width: tokens.spacing.space5),
            Expanded(flex: 4, child: preview),
          ],
        ),
      ],
    );
  }
}

class _NameCard extends StatelessWidget {
  const _NameCard({required this.compact});

  final bool compact;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final image = Semantics(
      image: true,
      label: l10n.shadowCardSemantics,
      child: AspectRatio(
        aspectRatio: 4 / 3,
        child: Image.asset(
          'assets/name-card/master.png',
          fit: BoxFit.contain,
          filterQuality: FilterQuality.medium,
        ),
      ),
    );
    final clipped = ClipRRect(
      borderRadius: BorderRadius.circular(UmbraRadii.lg),
      child: image,
    );
    return Center(
      child: ConstrainedBox(
        constraints: BoxConstraints(
          maxWidth: tokens.spacing.space8 * (compact ? 3 : 3.75),
        ),
        child: clipped,
      ),
    );
  }
}

class _NameFieldCard extends StatelessWidget {
  const _NameFieldCard({
    required this.state,
    required this.nameController,
    required this.nameLength,
    required this.nameTooLong,
    required this.showNameError,
    required this.onNameChanged,
  });

  final ShadowIntroState state;
  final TextEditingController nameController;
  final int nameLength;
  final bool nameTooLong;
  final bool showNameError;
  final ValueChanged<String> onNameChanged;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;

    return OnboardingCard(
      child: OnboardingField(
        label: l10n.shadowNameLabel,
        error: showNameError
            ? (nameTooLong ? l10n.shadowNameTooLong : l10n.shadowNameRequired)
            : null,
        helper: nameLength >= 30 && !nameTooLong
            ? l10n.shadowNameCounter(nameLength)
            : null,
        trailing: nameLength > 40
            ? Text(
                l10n.shadowNameCounter(nameLength),
                style: tokens.typography.caption.copyWith(
                  color: colors.crimson700,
                ),
              )
            : null,
        child: TextField(
          controller: nameController,
          enabled: !state.saving,
          textInputAction: TextInputAction.done,
          maxLines: 1,
          decoration: InputDecoration(hintText: l10n.shadowNameHint),
          onChanged: onNameChanged,
        ),
      ),
    );
  }
}

class _ToneCard extends StatelessWidget {
  const _ToneCard({required this.state, required this.onToneChanged});

  final ShadowIntroState state;
  final ValueChanged<String?> onToneChanged;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;

    return OnboardingCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            l10n.toneLabel,
            style: tokens.typography.label.copyWith(color: colors.textPrimary),
          ),
          SizedBox(height: tokens.spacing.space2),
          RadioGroup<String>(
            groupValue: state.tone,
            onChanged: onToneChanged,
            child: Row(
              children: [
                Expanded(
                  child: _ToneChoice(
                    value: 'plain',
                    title: l10n.tonePlain,
                    selected: state.tone == 'plain',
                    enabled: !state.saving,
                  ),
                ),
                Expanded(
                  child: _ToneChoice(
                    value: 'warm',
                    title: l10n.toneWarm,
                    selected: state.tone == 'warm',
                    enabled: !state.saving,
                  ),
                ),
                Expanded(
                  child: _ToneChoice(
                    value: 'formal',
                    title: l10n.toneFormal,
                    selected: state.tone == 'formal',
                    enabled: !state.saving,
                  ),
                ),
              ],
            ),
          ),
          SizedBox(height: tokens.spacing.space2),
          Text(
            switch (state.tone) {
              'warm' => l10n.toneWarmBody,
              'formal' => l10n.toneFormalBody,
              _ => l10n.tonePlainBody,
            },
            style: tokens.typography.caption.copyWith(
              color: colors.textSecondary,
            ),
          ),
        ],
      ),
    );
  }
}

class _ToneChoice extends StatelessWidget {
  const _ToneChoice({
    required this.value,
    required this.title,
    required this.selected,
    required this.enabled,
  });

  final String value;
  final String title;
  final bool selected;
  final bool enabled;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    return RadioListTile<String>(
      value: value,
      enabled: enabled,
      selected: selected,
      selectedTileColor: tokens.colors.dusk100,
      contentPadding: EdgeInsets.zero,
      dense: true,
      visualDensity: VisualDensity.compact,
      materialTapTargetSize: MaterialTapTargetSize.padded,
      horizontalTitleGap: 2,
      minLeadingWidth: 0,
      title: Text(
        title,
        textAlign: TextAlign.center,
        style: tokens.typography.label.copyWith(
          color: tokens.colors.textPrimary,
          fontWeight: FontWeight.w600,
        ),
      ),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(UmbraRadii.md),
      ),
    );
  }
}

class _PreviewCard extends StatelessWidget {
  const _PreviewCard({required this.state, required this.onRetry});

  final ShadowIntroState state;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final preview = state.saving ? const ShadowPreviewLoading() : state.preview;

    return OnboardingCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  l10n.previewLabel,
                  style: tokens.typography.label.copyWith(
                    color: colors.textSecondary,
                  ),
                ),
              ),
              Flexible(
                child: Wrap(
                  alignment: WrapAlignment.end,
                  spacing: tokens.spacing.space2,
                  runSpacing: tokens.spacing.space1,
                  children: [
                    if (state.name.trim().isNotEmpty)
                      UmbraStatusBadge(
                        label: state.name.trim(),
                        tone: UmbraBadgeTone.warning,
                      ),
                    UmbraStatusBadge(
                      label: l10n.previewAgentLabel,
                      tone: UmbraBadgeTone.accent,
                    ),
                  ],
                ),
              ),
            ],
          ),
          SizedBox(height: tokens.spacing.space4),
          switch (preview) {
            ShadowPreviewLoading() => _PreviewSkeleton(
              label: l10n.previewLoadingLabel,
            ),
            ShadowPreviewReady(:final text, :final generated) => Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Semantics(
                  liveRegion: true,
                  child: Text(
                    text,
                    style: tokens.typography.bodyLg.copyWith(
                      color: colors.textPrimary,
                    ),
                  ),
                ),
                if (!generated) ...[
                  SizedBox(height: tokens.spacing.space3),
                  _NotGeneratedNote(message: l10n.previewNotGenerated),
                ],
              ],
            ),
            ShadowPreviewUnavailable(:final tone) => Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Semantics(
                  liveRegion: true,
                  child: Text(
                    _fallback(l10n, tone),
                    style: tokens.typography.bodyLg.copyWith(
                      color: colors.textPrimary,
                    ),
                  ),
                ),
                SizedBox(height: tokens.spacing.space3),
                _NotGeneratedNote(message: l10n.previewNotGenerated),
                TextButton(
                  onPressed: onRetry,
                  style: TextButton.styleFrom(
                    minimumSize: Size(0, tokens.sizing.buttonHeight),
                  ),
                  child: Text(l10n.retryLabel),
                ),
              ],
            ),
          },
          SizedBox(height: tokens.spacing.space4),
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(
                Icons.shield_outlined,
                size: tokens.sizing.iconSm,
                color: colors.textSecondary,
              ),
              SizedBox(width: tokens.spacing.space2),
              Expanded(
                child: Text(
                  l10n.shadowDefaultRules,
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

  String _fallback(AppLocalizations l10n, String tone) {
    return switch (tone) {
      'warm' => l10n.previewWarmFallback,
      'formal' => l10n.previewFormalFallback,
      _ => l10n.previewPlainFallback,
    };
  }
}

class _PreviewSkeleton extends StatelessWidget {
  const _PreviewSkeleton({required this.label});

  final String label;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    return Semantics(
      label: label,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          UmbraSkeletonBox(height: tokens.spacing.space4),
          SizedBox(height: tokens.spacing.space2),
          UmbraSkeletonBox(height: tokens.spacing.space4),
          SizedBox(height: tokens.spacing.space2),
          FractionallySizedBox(
            widthFactor: 0.65,
            child: UmbraSkeletonBox(height: tokens.spacing.space4),
          ),
        ],
      ),
    );
  }
}

class _NotGeneratedNote extends StatelessWidget {
  const _NotGeneratedNote({required this.message});

  final String message;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(
          Icons.info_outline,
          size: tokens.sizing.iconSm,
          color: colors.textSecondary,
        ),
        SizedBox(width: tokens.spacing.space2),
        Expanded(
          child: Text(
            message,
            style: tokens.typography.caption.copyWith(
              color: colors.textSecondary,
            ),
          ),
        ),
      ],
    );
  }
}
