import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/connectivity/connectivity_monitor.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';

/// The shared frame every onboarding screen composes inside (Screens 1-5).
///
/// It paints the paper canvas, keeps a single quiet column at a readable
/// measure, and pins the primary action area to the bottom so the screen's
/// declared focus owns the first view. The offline notice is global to the
/// flow, so it renders here once rather than in each screen.
class OnboardingLayout extends StatelessWidget {
  const OnboardingLayout({
    super.key,
    this.appBar,
    required this.child,
    this.footer,
    this.maxWidth,
  });

  final PreferredSizeWidget? appBar;
  final Widget child;
  final Widget? footer;
  final double? maxWidth;

  @override
  Widget build(BuildContext context) {
    final spacing = context.umbraSpace;
    final width = maxWidth ?? spacing.space8 * 8;

    return UmbraScaffold(
      appBar: appBar,
      body: Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: width),
          child: Padding(
            padding: EdgeInsets.symmetric(horizontal: spacing.space5),
            child: Column(
              children: [
                const OnboardingOfflineNotice(),
                Expanded(
                  child: SingleChildScrollView(
                    padding: EdgeInsets.symmetric(vertical: spacing.space5),
                    child: child,
                  ),
                ),
                if (footer != null)
                  Padding(
                    padding: EdgeInsets.only(bottom: spacing.space5),
                    child: footer!,
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// The flow-wide offline notice; hidden while the connection is unknown or up.
///
/// It is a live region because reachability can drop while the screen is
/// already open (Screen 1 Offline, global flows).
class OnboardingOfflineNotice extends ConsumerWidget {
  const OnboardingOfflineNotice({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final online = ref.watch(isOnlineProvider);
    if (online != false) {
      return const SizedBox.shrink();
    }

    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    return Padding(
      padding: EdgeInsets.only(top: spacing.space3),
      child: UmbraInlineNotice(
        message: l10n.onboardingOfflineNotice,
        tone: UmbraNoticeTone.warning,
        icon: Icons.cloud_off_outlined,
        liveRegion: true,
      ),
    );
  }
}

/// The back action for a step whose previous step must stay reachable even
/// when the screen was opened from a deep link.
class OnboardingBackButton extends StatelessWidget {
  const OnboardingBackButton({super.key, required this.fallbackPath});

  final String fallbackPath;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final router = GoRouter.of(context);
    return IconButton(
      tooltip: l10n.backLabel,
      icon: const BackButtonIcon(),
      onPressed: () {
        if (router.canPop()) {
          router.pop();
        } else {
          context.go(fallbackPath);
        }
      },
    );
  }
}

/// A step title with its supporting line, set in the display and reading roles.
class OnboardingStepHeader extends StatelessWidget {
  const OnboardingStepHeader({
    super.key,
    required this.title,
    this.body,
    this.textAlign = TextAlign.start,
  });

  final String title;
  final String? body;
  final TextAlign textAlign;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return Column(
      crossAxisAlignment: textAlign == TextAlign.center
          ? CrossAxisAlignment.center
          : CrossAxisAlignment.start,
      children: [
        Text(
          title,
          textAlign: textAlign,
          style: type.display2.copyWith(color: colors.textPrimary),
        ),
        if (body != null) ...[
          SizedBox(height: spacing.space3),
          Text(
            body!,
            textAlign: textAlign,
            style: type.bodyLg.copyWith(color: colors.textSecondary),
          ),
        ],
      ],
    );
  }
}

/// A labelled group for a small set of controls inside the onboarding column.
class OnboardingFieldGroup extends StatelessWidget {
  const OnboardingFieldGroup({
    super.key,
    required this.label,
    required this.child,
    this.helper,
  });

  final String label;
  final String? helper;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: type.label.copyWith(color: colors.textSecondary)),
        SizedBox(height: spacing.space2),
        child,
        if (helper != null) ...[
          SizedBox(height: spacing.space2),
          Text(
            helper!,
            style: type.caption.copyWith(color: colors.textSecondary),
          ),
        ],
      ],
    );
  }
}
