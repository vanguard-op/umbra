import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_route.dart';
import '../../../app/theme/umbra_theme.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/shadow_intro_controller.dart';
import 'widgets/onboarding_layout.dart';

/// Screen 5: name the shadow, choose its voice, and see what it may do under
/// the default policy (FEAT-002, FEAT-013, Flow 1).
///
/// The shadow preview and the tone choice own the screen. On the tablet class
/// they sit side by side; on mobile the preview follows the tones in the same
/// column. The name card illustration points at the name field above them.
class ShadowIntroductionScreen extends ConsumerStatefulWidget {
  const ShadowIntroductionScreen({super.key});

  @override
  ConsumerState<ShadowIntroductionScreen> createState() =>
      _ShadowIntroductionScreenState();
}

class _ShadowIntroductionScreenState
    extends ConsumerState<ShadowIntroductionScreen> {
  final _name = TextEditingController();
  final _nameFocus = FocusNode();
  bool _touched = false;
  bool _navigated = false;

  @override
  void initState() {
    super.initState();
    ref.read(shadowIntroControllerProvider.notifier).load();
  }

  @override
  void dispose() {
    _name.dispose();
    _nameFocus.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final online = ref.watch(isOnlineProvider) ?? true;
    final wide = MediaQuery.sizeOf(context).width >= UmbraBreakpoints.tabletMin;

    final state = ref.watch(shadowIntroControllerProvider);

    ref.listen<ShadowIntroState>(shadowIntroControllerProvider, (
      previous,
      next,
    ) {
      if (next.saved && !_navigated) {
        _navigated = true;
        context.go(AppRoute.home.path);
      }
      if (next.name != _name.text && !_nameFocus.hasFocus) {
        _name.text = next.name;
      }
    });

    final count = _name.text.runes.length;
    final tooLong = count > 40;
    final empty = _name.text.trim().isEmpty;
    final nameError = tooLong
        ? l10n.shadowNameTooLong
        : (_touched && empty ? l10n.shadowNameRequired : null);
    final saving = state.saving;
    final canSave = !empty && !tooLong && !saving && online;

    void save() {
      ref.read(shadowIntroControllerProvider.notifier).save(name: _name.text);
    }

    final tones = <({String value, String label, String body})>[
      (value: 'plain', label: l10n.tonePlain, body: l10n.tonePlainBody),
      (value: 'warm', label: l10n.toneWarm, body: l10n.toneWarmBody),
      (value: 'formal', label: l10n.toneFormal, body: l10n.toneFormalBody),
    ];

    final toneColumn = OnboardingFieldGroup(
      label: l10n.toneLabel,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          for (var index = 0; index < tones.length; index++) ...[
            if (index > 0) SizedBox(height: spacing.space2),
            _ToneChoice(
              label: tones[index].label,
              body: tones[index].body,
              selected: state.tone == tones[index].value,
              onTap: saving
                  ? null
                  : () => ref
                        .read(shadowIntroControllerProvider.notifier)
                        .setTone(tones[index].value),
            ),
          ],
        ],
      ),
    );

    final previewCard = _ShadowPreviewCard(
      state: state.preview,
      tone: state.tone,
      saving: saving,
      onRetry: () =>
          ref.read(shadowIntroControllerProvider.notifier).retryPreview(),
    );

    final asset = Theme.of(context).brightness == Brightness.dark
        ? 'assets/name-card/dark.svg'
        : 'assets/name-card/master.svg';

    return OnboardingLayout(
      maxWidth: spacing.space8 * 12,
      appBar: UmbraAppBar(
        title: l10n.shadowTitle,
        leading: OnboardingBackButton(fallbackPath: AppRoute.profile.path),
      ),
      footer: UmbraButton(
        label: saving ? l10n.shadowSavingLabel : l10n.shadowContinue,
        expand: true,
        loading: saving,
        onPressed: canSave ? save : null,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          // The name card is a supporting mark here: the preview and the voice
          // choice are the screen's focus and must own the first view
          // (Screen 5 Visual Focus, Screen 5 Design note).
          Center(
            child: SvgPicture.asset(
              asset,
              width: wide ? spacing.space8 * 3 : spacing.space7 * 2,
              fit: BoxFit.contain,
              semanticsLabel: l10n.shadowCardSemantics,
            ),
          ),
          SizedBox(height: spacing.space4),
          OnboardingStepHeader(
            title: l10n.shadowHeadline,
            body: l10n.shadowBody,
          ),
          SizedBox(height: spacing.space4),
          UmbraField(
            controller: _name,
            focusNode: _nameFocus,
            label: l10n.shadowNameLabel,
            hint: l10n.shadowNameHint,
            errorText: nameError,
            enabled: !saving,
            textInputAction: TextInputAction.done,
            onChanged: (_) => setState(() => _touched = true),
          ),
          SizedBox(height: spacing.space1),
          Align(
            alignment: Alignment.centerRight,
            child: Text(
              l10n.shadowNameCounter(count),
              style: type.caption.copyWith(color: colors.textSecondary),
            ),
          ),
          if (state.settingsUnavailable) ...[
            SizedBox(height: spacing.space4),
            UmbraInlineNotice(
              message: l10n.shadowSettingsFailed,
              tone: UmbraNoticeTone.warning,
              liveRegion: true,
            ),
          ],
          SizedBox(height: spacing.space4),
          // The preview sits beside the voice choice at every device class so
          // the pair reads as one composed focus (Screen 5 Visual Focus).
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(flex: 4, child: toneColumn),
              SizedBox(width: spacing.space3),
              Expanded(flex: 5, child: previewCard),
            ],
          ),
          SizedBox(height: spacing.space4),
          UmbraInlineNotice(
            message: l10n.shadowDefaultRules,
            tone: UmbraNoticeTone.neutral,
            icon: Icons.policy_outlined,
          ),
          if (state.failure != null || state.error != null) ...[
            SizedBox(height: spacing.space4),
            UmbraErrorState(
              headline: l10n.onboardingGenericError,
              body: l10n.shadowSaveFailed,
              retryLabel: l10n.retryLabel,
              onRetry: canSave ? save : null,
            ),
          ],
          SizedBox(height: spacing.space2),
        ],
      ),
    );
  }
}

class _ToneChoice extends StatelessWidget {
  const _ToneChoice({
    required this.label,
    required this.body,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final String body;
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
      child: UmbraSurface(
        tone: selected ? UmbraSurfaceTone.secondary : UmbraSurfaceTone.canvas,
        border: true,
        onTap: onTap,
        padding: EdgeInsets.all(spacing.space3),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(
              selected
                  ? Icons.radio_button_checked
                  : Icons.radio_button_unchecked,
              size: sizing.iconMd,
              color: selected ? colors.dusk700 : colors.textSecondary,
            ),
            SizedBox(width: spacing.space3),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    label,
                    style: type.label.copyWith(color: colors.textPrimary),
                  ),
                  SizedBox(height: spacing.space1),
                  Text(
                    body,
                    style: type.caption.copyWith(color: colors.textSecondary),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _ShadowPreviewCard extends StatelessWidget {
  const _ShadowPreviewCard({
    required this.state,
    required this.tone,
    required this.saving,
    required this.onRetry,
  });

  final ShadowPreviewState state;
  final String tone;
  final bool saving;
  final VoidCallback onRetry;

  String _fallback(AppLocalizations l10n) {
    return switch (tone) {
      'warm' => l10n.previewWarmFallback,
      'formal' => l10n.previewFormalFallback,
      _ => l10n.previewPlainFallback,
    };
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    final skeleton = Semantics(
      label: l10n.previewLoadingLabel,
      child: ExcludeSemantics(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            UmbraSkeleton(height: spacing.space3),
            SizedBox(height: spacing.space2),
            UmbraSkeleton(height: spacing.space3),
            SizedBox(height: spacing.space2),
            FractionallySizedBox(
              widthFactor: 0.6,
              alignment: Alignment.centerLeft,
              child: UmbraSkeleton(height: spacing.space3),
            ),
          ],
        ),
      ),
    );

    final Widget body;
    if (saving) {
      body = skeleton;
    } else {
      body = switch (state) {
        ShadowPreviewLoading() => skeleton,
        ShadowPreviewReady(:final text, :final generated) => Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(text, style: type.bodyLg.copyWith(color: colors.textPrimary)),
            if (!generated) ...[
              SizedBox(height: spacing.space3),
              _PreviewNote(message: l10n.previewNotGenerated),
            ],
          ],
        ),
        ShadowPreviewUnavailable() => Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              _fallback(l10n),
              style: type.bodyLg.copyWith(color: colors.textPrimary),
            ),
            SizedBox(height: spacing.space3),
            _PreviewNote(message: l10n.previewNotGenerated),
            SizedBox(height: spacing.space3),
            UmbraButton(
              label: l10n.retryLabel,
              variant: UmbraButtonVariant.secondary,
              onPressed: onRetry,
            ),
          ],
        ),
      };
    }

    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      border: true,
      padding: EdgeInsets.all(spacing.space3),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: spacing.space2,
            runSpacing: spacing.space2,
            children: [
              Text(
                l10n.previewLabel,
                style: type.label.copyWith(color: colors.textSecondary),
              ),
              UmbraBadge(
                label: l10n.previewAgentLabel,
                tone: UmbraBadgeTone.info,
              ),
            ],
          ),
          SizedBox(height: spacing.space3),
          body,
        ],
      ),
    );
  }
}

class _PreviewNote extends StatelessWidget {
  const _PreviewNote({required this.message});

  final String message;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(
          Icons.info_outline,
          size: sizing.iconSm,
          color: colors.textSecondary,
        ),
        SizedBox(width: spacing.space2),
        Expanded(
          child: Text(
            message,
            style: type.caption.copyWith(color: colors.textSecondary),
          ),
        ),
      ],
    );
  }
}
