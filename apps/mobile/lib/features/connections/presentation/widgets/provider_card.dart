import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../controllers/connections_controller.dart';
import '../../data/connections_models.dart';
import '../connections_format.dart';

/// One provider card on Screen 14 (Screen 14 Provider card).
///
/// The card carries the grant status and scope list, which own the screen, and
/// one action: Connect/Reconnect when there is no usable grant, Disconnect when
/// the grant is active. Every write notice stays inside the card so a failure
/// never hides the provider it belongs to.
class ProviderCard extends StatelessWidget {
  const ProviderCard({
    super.key,
    required this.provider,
    required this.data,
    required this.onConnect,
    required this.onRevoke,
    required this.onRefresh,
  });

  final String provider;
  final ConnectionsData data;
  final VoidCallback onConnect;
  final ValueChanged<ConnectionView> onRevoke;
  final VoidCallback onRefresh;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final sizing = context.umbraSize;
    final grant = data.connectionFor(provider);
    final providerName = connectionProviderLabel(l10n, provider);
    final connecting = data.connectingProvider == provider;
    final disconnecting = grant != null && data.disconnectingId == grant.id;
    final canWrite = data.canWrite;
    final scopes = grant == null
        ? const <String>[]
        : connectionScopeLabels(l10n, grant);

    return Semantics(
      container: true,
      label: '$providerName, ${connectionStatusLabel(l10n, grant)}',
      child: UmbraSurface(
        tone: UmbraSurfaceTone.secondary,
        padding: EdgeInsets.all(spacing.space5),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Container(
                  width: sizing.buttonHeight,
                  height: sizing.buttonHeight,
                  decoration: BoxDecoration(
                    color: colors.surface,
                    borderRadius: BorderRadius.circular(UmbraRadii.md),
                  ),
                  child: Icon(
                    Icons.account_circle_outlined,
                    size: sizing.iconLg,
                    color: colors.textSecondary,
                  ),
                ),
                SizedBox(width: spacing.space3),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        providerName,
                        style: type.heading2.copyWith(
                          color: colors.textPrimary,
                        ),
                      ),
                      SizedBox(height: spacing.space1),
                      _ProviderStatusBadge(
                        label: connectionStatusLabel(l10n, grant),
                        tone: connectionStatusTone(grant),
                        icon: connectionStatusIcon(grant),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            if (scopes.isNotEmpty) ...[
              SizedBox(height: spacing.space4),
              Text(
                l10n.connectionsScopesLabel,
                style: type.caption.copyWith(color: colors.textSecondary),
              ),
              SizedBox(height: spacing.space2),
              Wrap(
                spacing: spacing.space2,
                runSpacing: spacing.space2,
                children: [
                  for (final scope in scopes) _ScopeChip(label: scope),
                ],
              ),
            ],
            if (grant != null) ...[
              SizedBox(height: spacing.space3),
              Text(
                grant.isActive
                    ? l10n.connectionsConnectedSince(
                        connectionDateLabel(l10n, grant.connectedAt),
                      )
                    : l10n.connectionsLastConnected(
                        connectionDateLabel(l10n, grant.connectedAt),
                      ),
                style: type.caption.copyWith(color: colors.textSecondary),
              ),
            ],
            if (data.requestedProvider == provider) ...[
              SizedBox(height: spacing.space3),
              UmbraInlineNotice(
                message: l10n.connectionsAwaiting(providerName),
                tone: UmbraNoticeTone.info,
                actionLabel: l10n.connectionsRefresh,
                onAction: onRefresh,
                liveRegion: true,
              ),
            ],
            if (data.launchFailedProvider == provider) ...[
              SizedBox(height: spacing.space3),
              UmbraInlineNotice(
                message: l10n.connectionsLaunchError,
                tone: UmbraNoticeTone.danger,
                liveRegion: true,
              ),
            ],
            if (data.authorizationErrorProvider == provider) ...[
              SizedBox(height: spacing.space3),
              UmbraInlineNotice(
                message: l10n.connectionsConnectError(providerName),
                tone: UmbraNoticeTone.danger,
                actionLabel: canWrite ? l10n.retryLabel : null,
                onAction: canWrite ? onConnect : null,
                liveRegion: true,
              ),
            ],
            if (data.revokedProvider == provider) ...[
              SizedBox(height: spacing.space3),
              UmbraInlineNotice(
                message: l10n.connectionsRevoked(providerName),
                tone: UmbraNoticeTone.success,
                liveRegion: true,
              ),
            ],
            if (grant != null && data.revokeErrorId == grant.id) ...[
              SizedBox(height: spacing.space3),
              UmbraInlineNotice(
                message: l10n.connectionsRevokeError(providerName),
                tone: UmbraNoticeTone.danger,
                actionLabel: canWrite ? l10n.retryLabel : null,
                onAction: canWrite ? () => onRevoke(grant) : null,
                liveRegion: true,
              ),
            ],
            SizedBox(height: spacing.space4),
            if (grant != null && grant.isActive)
              UmbraButton(
                label: disconnecting
                    ? l10n.connectionsDisconnecting(providerName)
                    : l10n.connectionsDisconnect(providerName),
                variant: UmbraButtonVariant.secondary,
                icon: Icons.link_off,
                loading: disconnecting,
                expand: true,
                onPressed: canWrite && !disconnecting
                    ? () => onRevoke(grant)
                    : null,
              )
            else
              UmbraButton(
                label: connecting
                    ? l10n.connectionsOpening(providerName)
                    : grant == null
                    ? l10n.connectionsConnect(providerName)
                    : l10n.connectionsReconnect(providerName),
                icon: Icons.open_in_new,
                loading: connecting,
                expand: true,
                onPressed: canWrite && !connecting ? onConnect : null,
              ),
          ],
        ),
      ),
    );
  }
}

class _ProviderStatusBadge extends StatelessWidget {
  const _ProviderStatusBadge({
    required this.label,
    required this.tone,
    required this.icon,
  });

  final String label;
  final UmbraBadgeTone tone;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    final (background, foreground) = switch (tone) {
      UmbraBadgeTone.neutral => (colors.ink200, colors.ink700),
      UmbraBadgeTone.info => (colors.dusk100, colors.dusk700),
      UmbraBadgeTone.success => (colors.sage100, colors.sage700),
      UmbraBadgeTone.warning => (colors.clay100, colors.clay700),
      UmbraBadgeTone.danger => (colors.crimson100, colors.crimson700),
    };

    return DecoratedBox(
      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(UmbraRadii.sm),
      ),
      child: Padding(
        padding: EdgeInsets.symmetric(
          horizontal: spacing.space2,
          vertical: spacing.space1,
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: sizing.iconSm, color: foreground),
            SizedBox(width: spacing.space1),
            Flexible(
              child: Text(
                label,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: type.caption.copyWith(color: foreground),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _ScopeChip extends StatelessWidget {
  const _ScopeChip({required this.label});

  final String label;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return DecoratedBox(
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(UmbraRadii.sm),
        border: Border.all(color: colors.border),
      ),
      child: Padding(
        padding: EdgeInsets.symmetric(
          horizontal: spacing.space2,
          vertical: spacing.space1,
        ),
        child: Text(
          label,
          style: type.caption.copyWith(color: colors.textSecondary),
        ),
      ),
    );
  }
}
