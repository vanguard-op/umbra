import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_state_views.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';

/// The onboarding page frame: app bar, safe area, keyboard avoiding scroll, and
/// a centered column sized from the device class (screens 1-5).
class OnboardingScaffold extends StatelessWidget {
  const OnboardingScaffold({
    super.key,
    this.title,
    this.showBack = true,
    this.onBack,
    this.maxWidth,
    required this.child,
  });

  final String? title;
  final bool showBack;
  final VoidCallback? onBack;
  final double? maxWidth;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final width = MediaQuery.sizeOf(context).width;
    final deviceClass = umbraDeviceClassForWidth(width);
    final horizontal = deviceClass == UmbraDeviceClass.mobile
        ? tokens.spacing.space5
        : tokens.spacing.space6;
    final vertical = deviceClass == UmbraDeviceClass.mobile
        ? tokens.spacing.space5
        : tokens.spacing.space7;
    final contentWidth = maxWidth ?? tokens.spacing.space8 * 9;

    return Scaffold(
      appBar: title == null
          ? null
          : AppBar(
              title: Text(title!),
              leading: showBack
                  ? IconButton(
                      tooltip: AppLocalizations.of(context).backLabel,
                      onPressed:
                          onBack ?? () => Navigator.of(context).maybePop(),
                      icon: const Icon(Icons.arrow_back),
                    )
                  : null,
            ),
      body: SafeArea(
        top: title == null,
        child: LayoutBuilder(
          builder: (context, constraints) {
            return SingleChildScrollView(
              padding: EdgeInsets.symmetric(
                horizontal: horizontal,
                vertical: vertical,
              ),
              child: Center(
                child: ConstrainedBox(
                  constraints: BoxConstraints(
                    maxWidth: contentWidth,
                    minHeight: constraints.maxHeight - vertical * 2,
                  ),
                  child: child,
                ),
              ),
            );
          },
        ),
      ),
    );
  }
}

/// The quiet surface onboarding forms sit on; shade and elevation come before
/// borders (branding.md Design Character).
class OnboardingCard extends StatelessWidget {
  const OnboardingCard({super.key, required this.child, this.padding});

  final Widget child;
  final EdgeInsetsGeometry? padding;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final inset = tokens.spacing.space5;
    final shadows = tokens.shadows.shadow1;
    return DecoratedBox(
      decoration: BoxDecoration(
        color: tokens.colors.surfaceSecondary,
        borderRadius: BorderRadius.circular(UmbraRadii.lg),
        boxShadow: [...shadows],
      ),
      child: Material(
        // ListTiles inside a card need a Material ancestor for their ink
        // splashes; transparency keeps the card's own shade and shadow.
        type: MaterialType.transparency,
        borderRadius: BorderRadius.circular(UmbraRadii.lg),
        clipBehavior: Clip.antiAlias,
        child: Padding(padding: padding ?? EdgeInsets.all(inset), child: child),
      ),
    );
  }
}

/// The step heading and its supporting line.
class OnboardingHeading extends StatelessWidget {
  const OnboardingHeading({
    super.key,
    required this.headline,
    this.body,
    this.alignment = TextAlign.start,
  });

  final String headline;
  final String? body;
  final TextAlign alignment;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    return Column(
      crossAxisAlignment: alignment == TextAlign.center
          ? CrossAxisAlignment.center
          : CrossAxisAlignment.start,
      children: [
        Semantics(
          header: true,
          child: Text(
            headline,
            textAlign: alignment,
            style: tokens.typography.display2.copyWith(
              color: tokens.colors.textPrimary,
            ),
          ),
        ),
        if (body != null) ...[
          SizedBox(height: tokens.spacing.space3),
          Text(
            body!,
            textAlign: alignment,
            style: tokens.typography.bodyLg.copyWith(
              color: tokens.colors.textSecondary,
            ),
          ),
        ],
      ],
    );
  }
}

/// The full-width primary action with an in-place progress state.
class OnboardingPrimaryButton extends StatelessWidget {
  const OnboardingPrimaryButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.busy = false,
    this.busyLabel,
  });

  final String label;
  final VoidCallback? onPressed;
  final bool busy;
  final String? busyLabel;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;
    final showProgress = busy;

    return SizedBox(
      width: double.infinity,
      child: FilledButton(
        onPressed: busy ? null : onPressed,
        child: showProgress
            ? Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  SizedBox(
                    width: tokens.sizing.iconSm,
                    height: tokens.sizing.iconSm,
                    child: CircularProgressIndicator(
                      strokeWidth: tokens.focus.width,
                      color: colors.ink100,
                    ),
                  ),
                  SizedBox(width: tokens.spacing.space3),
                  Flexible(child: Text(busyLabel ?? label)),
                ],
              )
            : Text(label),
      ),
    );
  }
}

/// An inline error that leaves healthy sections usable (global Error state).
class OnboardingError extends StatelessWidget {
  const OnboardingError({
    super.key,
    required this.message,
    this.onRetry,
    this.actionLabel,
    this.onAction,
    this.showSupport = false,
  });

  final String message;
  final VoidCallback? onRetry;
  final String? actionLabel;
  final VoidCallback? onAction;
  final bool showSupport;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final inset = tokens.spacing.space4;

    return Semantics(
      liveRegion: true,
      child: Container(
        padding: EdgeInsets.all(inset),
        decoration: BoxDecoration(
          color: colors.crimson100,
          borderRadius: BorderRadius.circular(UmbraRadii.md),
          border: Border.all(color: colors.crimson300),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(
                  Icons.error_outline,
                  size: tokens.sizing.iconMd,
                  color: colors.crimson700,
                ),
                SizedBox(width: tokens.spacing.space3),
                Expanded(
                  child: Text(
                    message,
                    style: tokens.typography.body.copyWith(
                      color: colors.crimson900,
                    ),
                  ),
                ),
              ],
            ),
            if (onRetry != null || onAction != null || showSupport) ...[
              SizedBox(height: tokens.spacing.space3),
              Wrap(
                spacing: tokens.spacing.space3,
                runSpacing: tokens.spacing.space2,
                children: [
                  if (onRetry != null)
                    TextButton(
                      onPressed: onRetry,
                      style: TextButton.styleFrom(
                        foregroundColor: colors.crimson700,
                        minimumSize: Size(0, tokens.sizing.buttonHeight),
                      ),
                      child: Text(l10n.retryLabel),
                    ),
                  if (onAction != null && actionLabel != null)
                    TextButton(
                      onPressed: onAction,
                      style: TextButton.styleFrom(
                        foregroundColor: colors.crimson700,
                        minimumSize: Size(0, tokens.sizing.buttonHeight),
                      ),
                      child: Text(actionLabel!),
                    ),
                  if (showSupport) const OnboardingSupportLink(),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }
}

/// The support exit Screen 2's Error state declares.
class OnboardingSupportLink extends StatelessWidget {
  const OnboardingSupportLink({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    return TextButton(
      onPressed: () => _openSupport(context),
      style: TextButton.styleFrom(
        foregroundColor: tokens.colors.crimson700,
        minimumSize: Size(0, tokens.sizing.buttonHeight),
      ),
      child: Text(l10n.supportLinkLabel),
    );
  }

  Future<void> _openSupport(BuildContext context) async {
    final l10n = AppLocalizations.of(context);
    final uri = Uri(
      scheme: 'mailto',
      path: l10n.supportEmail,
      queryParameters: {'subject': 'Umbra support'},
    );
    try {
      await launchUrl(uri, mode: LaunchMode.externalApplication);
    } catch (_) {
      if (!context.mounted) {
        return;
      }
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(l10n.supportEmail)));
    }
  }
}

/// The offline state notice (global Offline state).
class OnboardingOfflineNotice extends StatelessWidget {
  const OnboardingOfflineNotice({super.key});

  @override
  Widget build(BuildContext context) {
    return UmbraOfflineNotice(
      message: AppLocalizations.of(context).onboardingOfflineNotice,
    );
  }
}

/// A quiet inline notice for a state that is not an error, such as the code
/// fallback or a defaulted time zone.
class OnboardingNotice extends StatelessWidget {
  const OnboardingNotice({
    super.key,
    required this.message,
    this.icon = Icons.info_outline,
  });

  final String message;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;
    final inset = tokens.spacing.space4;
    return Semantics(
      liveRegion: true,
      child: Container(
        width: double.infinity,
        padding: EdgeInsets.all(inset),
        decoration: BoxDecoration(
          color: colors.dusk100,
          borderRadius: BorderRadius.circular(UmbraRadii.md),
        ),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(icon, size: tokens.sizing.iconMd, color: colors.dusk700),
            SizedBox(width: tokens.spacing.space3),
            Expanded(
              child: Text(
                message,
                style: tokens.typography.body.copyWith(color: colors.dusk900),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// A labeled form block; the field keeps the theme's tokenised input styling.
class OnboardingField extends StatelessWidget {
  const OnboardingField({
    super.key,
    required this.label,
    required this.child,
    this.helper,
    this.error,
    this.trailing,
  });

  final String label;
  final Widget child;
  final String? helper;
  final String? error;
  final Widget? trailing;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Expanded(
              child: Text(
                label,
                style: tokens.typography.label.copyWith(
                  color: tokens.colors.textPrimary,
                ),
              ),
            ),
            ?trailing,
          ],
        ),
        SizedBox(height: tokens.spacing.space2),
        Semantics(label: label, child: child),
        if (error != null) ...[
          SizedBox(height: tokens.spacing.space2),
          Semantics(
            liveRegion: true,
            child: Text(
              error!,
              style: tokens.typography.caption.copyWith(
                color: tokens.colors.crimson700,
              ),
            ),
          ),
        ] else if (helper != null) ...[
          SizedBox(height: tokens.spacing.space2),
          Text(
            helper!,
            style: tokens.typography.caption.copyWith(
              color: tokens.colors.textSecondary,
            ),
          ),
        ],
      ],
    );
  }
}

/// The quiet brand plate used on Welcome: the supplied mark on its own white
/// field, rounded so it sits on either theme without a hard white square.
class BrandMarkPlate extends StatelessWidget {
  const BrandMarkPlate({super.key, this.size});

  final double? size;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final dimension = size ?? tokens.spacing.space8 * 2.25;
    final shadows = tokens.shadows.shadow2;
    final inset = tokens.spacing.space3;
    return Semantics(
      label: AppLocalizations.of(context).welcomeBrandSemantics,
      image: true,
      child: Container(
        width: dimension,
        height: dimension,
        decoration: BoxDecoration(
          color: tokens.colors.surface,
          borderRadius: BorderRadius.circular(UmbraRadii.lg),
          boxShadow: [...shadows],
        ),
        clipBehavior: Clip.antiAlias,
        child: Padding(
          padding: EdgeInsets.all(inset),
          child: SvgPicture.asset(
            'assets/brand/master.svg',
            fit: BoxFit.contain,
          ),
        ),
      ),
    );
  }
}
