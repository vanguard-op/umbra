import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/connections_controller.dart';
import '../data/connections_models.dart';
import 'connections_format.dart';
import 'widgets/provider_card.dart';

/// Screen 14: connect or revoke the email and calendar accounts the shadow may
/// act in (FEAT-006).
///
/// Each provider card carries the grant status and scope list, the screen's
/// declared focus. The empty, loading, error, offline, reconnect, launching,
/// confirming, submitting, success, and failure states are all composed here.
class ConnectionsScreen extends ConsumerWidget {
  const ConnectionsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final async = ref.watch(connectionsControllerProvider);
    final router = GoRouter.maybeOf(context);

    return UmbraScaffold(
      appBar: UmbraAppBar(
        title: l10n.connectionsTitle,
        subtitle: l10n.connectionsIntro,
        backTooltip: l10n.backLabel,
        leading: IconButton(
          tooltip: l10n.backLabel,
          icon: const BackButtonIcon(),
          // A deep link can land here without Settings beneath it; the back
          // action then opens Settings instead of popping an empty stack.
          onPressed: () {
            if (router?.canPop() ?? false) {
              router!.pop();
            } else {
              context.go('/settings');
            }
          },
        ),
      ),
      body: async.when(
        loading: () => _frame(context, const _ConnectionsSkeleton()),
        error: (error, stack) => _frame(
          context,
          UmbraErrorState(
            headline: l10n.connectionsLoadError,
            body: l10n.onboardingGenericError,
            retryLabel: l10n.retryLabel,
            onRetry: () =>
                ref.read(connectionsControllerProvider.notifier).refresh(),
          ),
        ),
        data: (data) => _buildBody(context, ref, data),
      ),
    );
  }

  Widget _buildBody(
    BuildContext context,
    WidgetRef ref,
    ConnectionsData data,
  ) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final providers = [
      ...connectionProviders,
      for (final grant in data.connections)
        if (!connectionProviders.contains(grant.provider)) grant.provider,
    ];

    final children = <Widget>[
      if (data.offline) ...[
        UmbraInlineNotice(
          message: l10n.connectionsOffline,
          tone: UmbraNoticeTone.warning,
          icon: Icons.cloud_off_outlined,
        ),
        SizedBox(height: spacing.space5),
      ],
      if (data.failed) ...[
        UmbraErrorState(
          headline: l10n.connectionsLoadError,
          body: l10n.onboardingGenericError,
          retryLabel: l10n.retryLabel,
          onRetry: () =>
              ref.read(connectionsControllerProvider.notifier).refresh(),
        ),
        SizedBox(height: spacing.space5),
      ],
      if (data.connections.isEmpty && !data.failed) ...[
        Text(
          l10n.connectionsEmptyHeadline,
          style: context.umbraType.heading1.copyWith(
            color: context.umbraColors.textPrimary,
          ),
        ),
        SizedBox(height: spacing.space1),
        Text(
          l10n.connectionsEmptyBody,
          style: context.umbraType.body.copyWith(
            color: context.umbraColors.textSecondary,
          ),
        ),
        SizedBox(height: spacing.space5),
      ],
      for (var index = 0; index < providers.length; index++) ...[
        if (index > 0) SizedBox(height: spacing.space4),
        ProviderCard(
          provider: providers[index],
          data: data,
          onConnect: () => ref
              .read(connectionsControllerProvider.notifier)
              .connect(providers[index]),
          onRevoke: (grant) => _confirmDisconnect(
            context,
            ref,
            providers[index],
            grant,
          ),
          onRefresh: () =>
              ref.read(connectionsControllerProvider.notifier).refresh(),
        ),
      ],
    ];

    return RefreshIndicator(
      onRefresh: () => ref.read(connectionsControllerProvider.notifier).refresh(),
      child: _list(context, children),
    );
  }

  Future<void> _confirmDisconnect(
    BuildContext context,
    WidgetRef ref,
    String provider,
    ConnectionView grant,
  ) async {
    final l10n = AppLocalizations.of(context);
    final providerName = connectionProviderLabel(l10n, provider);
    final spacing = context.umbraSpace;
    final confirmed = await UmbraDialog.show(
      context,
      title: l10n.connectionsDisconnectTitle(providerName),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(connectionDisconnectBody(l10n, providerName, grant)),
          SizedBox(height: spacing.space2),
          Text(l10n.connectionsDisconnectStopNote),
        ],
      ),
      cancelLabel: l10n.connectionsDisconnectCancel,
      confirmLabel: l10n.connectionsDisconnectConfirm,
      destructive: true,
    );
    if (confirmed != true || !context.mounted) {
      return;
    }
    await ref.read(connectionsControllerProvider.notifier).revoke(grant);
  }
}

class _ConnectionsSkeleton extends StatelessWidget {
  const _ConnectionsSkeleton();

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;

    return Semantics(
      container: true,
      label: l10n.connectionsLoading,
      child: ExcludeSemantics(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            for (var index = 0; index < 2; index++) ...[
              if (index > 0) SizedBox(height: spacing.space4),
              UmbraSurface(
                tone: UmbraSurfaceTone.secondary,
                padding: EdgeInsets.all(spacing.space5),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        UmbraSkeleton(
                          width: sizing.buttonHeight,
                          height: sizing.buttonHeight,
                          borderRadius: UmbraRadii.md,
                        ),
                        SizedBox(width: spacing.space3),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              UmbraSkeleton(
                                width: spacing.space8 * 2,
                                height: spacing.space4,
                              ),
                              SizedBox(height: spacing.space2),
                              UmbraSkeleton(
                                width: spacing.space8,
                                height: spacing.space3,
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                    SizedBox(height: spacing.space4),
                    UmbraSkeleton(height: spacing.space3),
                    SizedBox(height: spacing.space2),
                    FractionallySizedBox(
                      widthFactor: 0.7,
                      alignment: Alignment.centerLeft,
                      child: UmbraSkeleton(height: spacing.space3),
                    ),
                    SizedBox(height: spacing.space5),
                    UmbraSkeleton(
                      height: sizing.buttonHeight,
                      borderRadius: UmbraRadii.md,
                    ),
                  ],
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

Widget _frame(BuildContext context, Widget child) {
  final spacing = context.umbraSpace;
  return ListView(
    physics: const AlwaysScrollableScrollPhysics(),
    padding: EdgeInsets.fromLTRB(
      _gutter(context),
      spacing.space4,
      _gutter(context),
      spacing.space6,
    ),
    children: [
      Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: _contentWidth(context)),
          child: child,
        ),
      ),
    ],
  );
}

Widget _list(BuildContext context, List<Widget> children) {
  final spacing = context.umbraSpace;
  return ListView(
    physics: const AlwaysScrollableScrollPhysics(),
    padding: EdgeInsets.fromLTRB(
      _gutter(context),
      spacing.space4,
      _gutter(context),
      spacing.space6,
    ),
    children: [
      Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: _contentWidth(context)),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: children,
          ),
        ),
      ),
    ],
  );
}

double _gutter(BuildContext context) {
  return switch (context.umbra.deviceClass) {
    UmbraDeviceClass.mobile ||
    UmbraDeviceClass.phablet => context.umbraSpace.space4,
    _ => context.umbraSpace.space8,
  };
}

double _contentWidth(BuildContext context) {
  return switch (context.umbra.deviceClass) {
    UmbraDeviceClass.mobile || UmbraDeviceClass.phablet => double.infinity,
    _ => context.umbraSpace.space8 * 12,
  };
}
