import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/settings_format.dart';
import '../../data/settings_models.dart';

/// The Screen 18 registered-devices section: the owner's passkeys with their
/// transports and last-used time (PasskeyCredential, FEAT-001, NFR-019).
///
/// Loading, empty, error, never-used, and read-only offline treatments are all
/// real; the remove action confirms before it calls the controller.
class DeviceSection extends StatelessWidget {
  const DeviceSection({
    super.key,
    required this.passkeys,
    required this.loading,
    required this.failed,
    required this.offline,
    required this.removed,
    required this.removeFailed,
    required this.onRetry,
    required this.onRemove,
  });

  final List<PasskeyCredentialView>? passkeys;
  final bool loading;
  final bool failed;
  final bool offline;
  final bool removed;
  final bool removeFailed;
  final VoidCallback onRetry;
  final Future<void> Function(String passkeyId) onRemove;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    if (loading) {
      return _DeviceSkeleton(label: l10n.settingsDevicesLoading);
    }

    final items = passkeys;
    if (items == null) {
      if (failed) {
        return _SectionCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              _heading(context, l10n),
              SizedBox(height: spacing.space3),
              UmbraErrorState(
                headline: l10n.settingsDevicesLoadError,
                body: l10n.settingsDevicesIntro,
                retryLabel: l10n.retryLabel,
                onRetry: onRetry,
              ),
            ],
          ),
        );
      }
      return _SectionCard(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            _heading(context, l10n),
            SizedBox(height: spacing.space3),
            UmbraInlineNotice(
              message: l10n.settingsDevicesOffline,
              tone: UmbraNoticeTone.warning,
              icon: Icons.cloud_off_outlined,
            ),
          ],
        ),
      );
    }

    return _SectionCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _heading(context, l10n),
          SizedBox(height: spacing.space1),
          Text(
            l10n.settingsDevicesIntro,
            style: context.umbraType.body.copyWith(
              color: context.umbraColors.textSecondary,
            ),
          ),
          if (failed) ...[
            SizedBox(height: spacing.space4),
            UmbraInlineNotice(
              message: l10n.settingsDevicesLoadError,
              tone: UmbraNoticeTone.warning,
              actionLabel: l10n.retryLabel,
              onAction: onRetry,
              liveRegion: true,
            ),
          ],
          if (removed) ...[
            SizedBox(height: spacing.space4),
            UmbraInlineNotice(
              message: l10n.settingsDeviceRemoved,
              tone: UmbraNoticeTone.success,
              liveRegion: true,
            ),
          ],
          if (removeFailed) ...[
            SizedBox(height: spacing.space4),
            UmbraInlineNotice(
              message: l10n.settingsDeviceRemoveError,
              tone: UmbraNoticeTone.danger,
              liveRegion: true,
            ),
          ],
          SizedBox(height: spacing.space4),
          if (items.isEmpty)
            UmbraEmptyState(
              compact: true,
              icon: Icons.key_outlined,
              headline: l10n.settingsDevicesEmptyTitle,
              body: l10n.settingsDevicesEmptyBody,
            )
          else
            for (var index = 0; index < items.length; index++)
              _DeviceRow(
                passkey: items[index],
                showDivider: index != items.length - 1,
                removable: !offline,
                onRemove: () => _confirmRemove(context, items[index]),
              ),
        ],
      ),
    );
  }

  Widget _heading(BuildContext context, AppLocalizations l10n) {
    return Text(
      l10n.settingsDevicesHeading,
      style: context.umbraType.heading2.copyWith(
        color: context.umbraColors.textPrimary,
      ),
    );
  }

  Future<void> _confirmRemove(
    BuildContext context,
    PasskeyCredentialView passkey,
  ) async {
    final l10n = AppLocalizations.of(context);
    final confirmed = await UmbraDialog.show(
      context,
      title: l10n.settingsDeviceRemoveTitle,
      content: Text(
        l10n.settingsDeviceRemoveBody,
        style: context.umbraType.body.copyWith(
          color: context.umbraColors.textPrimary,
        ),
      ),
      cancelLabel: l10n.settingsDeviceRemoveCancel,
      confirmLabel: l10n.settingsDeviceRemoveConfirm,
      destructive: true,
    );
    if (confirmed == true) {
      await onRemove(passkey.id);
    }
  }
}

class _DeviceRow extends StatelessWidget {
  const _DeviceRow({
    required this.passkey,
    required this.showDivider,
    required this.removable,
    required this.onRemove,
  });

  final PasskeyCredentialView passkey;
  final bool showDivider;
  final bool removable;
  final VoidCallback onRemove;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final locale = Localizations.localeOf(context).toLanguageTag();
    final detail = passkey.neverUsed
        ? l10n.settingsDeviceNeverUsedDetail(
            formatPasskeyTimestamp(passkey.createdAt, locale),
          )
        : l10n.settingsDeviceLastUsedDetail(
            formatPasskeyTimestamp(passkey.lastUsedAt, locale),
          );
    final transports = passkey.transports.trim();
    final title = transports.isEmpty
        ? l10n.settingsDeviceUnknownTransport
        : _transportLabel(l10n, transports);

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        ConstrainedBox(
          constraints: BoxConstraints(minHeight: sizing.buttonHeight),
          child: Padding(
            padding: EdgeInsets.symmetric(
              horizontal: spacing.space4,
              vertical: spacing.space3,
            ),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        title,
                        style: type.bodyLg.copyWith(color: colors.textPrimary),
                      ),
                      SizedBox(height: spacing.space1),
                      Text(
                        detail,
                        style: type.body.copyWith(color: colors.textSecondary),
                      ),
                    ],
                  ),
                ),
                if (removable) ...[
                  SizedBox(width: spacing.space2),
                  IconButton(
                    tooltip: l10n.settingsDeviceRemove,
                    onPressed: onRemove,
                    icon: Icon(
                      Icons.delete_outline,
                      size: sizing.iconMd,
                      color: colors.crimson700,
                    ),
                  ),
                ],
              ],
            ),
          ),
        ),
        if (showDivider)
          Divider(height: spacing.space1, thickness: 1, color: colors.border),
      ],
    );
  }

  String _transportLabel(AppLocalizations l10n, String transports) {
    final tokens = transports
        .toLowerCase()
        .split(RegExp(r'\s+'))
        .where((token) => token.isNotEmpty);
    final labels = <String>[];
    for (final token in tokens) {
      final label = switch (token) {
        'internal' => l10n.settingsTransportInternal,
        'hybrid' => l10n.settingsTransportHybrid,
        'usb' => l10n.settingsTransportUsb,
        'nfc' => l10n.settingsTransportNfc,
        'ble' => l10n.settingsTransportBle,
        'smart-card' || 'smartcard' => l10n.settingsTransportSmartCard,
        _ => token[0].toUpperCase() + token.substring(1),
      };
      labels.add(label);
    }
    return labels.join(', ');
  }
}

class _SectionCard extends StatelessWidget {
  const _SectionCard({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(context.umbraSpace.space4),
      child: child,
    );
  }
}

class _DeviceSkeleton extends StatelessWidget {
  const _DeviceSkeleton({required this.label});

  final String label;

  @override
  Widget build(BuildContext context) {
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    return Semantics(
      container: true,
      label: label,
      child: ExcludeSemantics(
        child: _SectionCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              UmbraSkeleton(
                height: spacing.space5,
                width: spacing.space8 * 2,
                borderRadius: UmbraRadii.sm,
              ),
              SizedBox(height: spacing.space4),
              for (var index = 0; index < 3; index++) ...[
                UmbraSkeleton(
                  height: sizing.inputHeight,
                  borderRadius: UmbraRadii.md,
                ),
                if (index != 2) SizedBox(height: spacing.space3),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
