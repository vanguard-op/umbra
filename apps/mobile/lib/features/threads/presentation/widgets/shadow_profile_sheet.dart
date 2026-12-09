import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/session/session_providers.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../settings/settings_routes.dart';
import '../../controllers/thread_controller.dart';
import '../../data/thread_models.dart';
import '../../data/thread_selection.dart';
import '../thread_format.dart';
import 'thread_block_dialog.dart';
import 'thread_report_dialog.dart';

/// Screen 8's shadow profile (Screen 8 Shadow profile; FEAT-009).
///
/// It names the shadow and the owner it acts for, states that the shadow is an
/// automated agent, and carries the same Report, Block or Unblock, and Withdraw
/// consent choices as the thread menu. An owner-shadow conversation offers a
/// Voice settings path instead, and the voice itself stays on the thread's
/// indicator rather than appearing here.
abstract final class ShadowProfileSheet {
  static Future<void> show(
    BuildContext context, {
    required String threadId,
    required ThreadData data,
  }) {
    final l10n = AppLocalizations.of(context);
    return UmbraSheet.show<void>(
      context,
      title: l10n.threadProfileTitle,
      child: _ShadowProfileBody(threadId: threadId, initial: data),
    );
  }
}

class _ShadowProfileBody extends ConsumerStatefulWidget {
  const _ShadowProfileBody({required this.threadId, required this.initial});

  final String threadId;

  /// The thread as it stood when the sheet opened. The sheet keeps naming the
  /// shadow and owner from it if the live read drops out.
  final ThreadData initial;

  @override
  ConsumerState<_ShadowProfileBody> createState() => _ShadowProfileBodyState();
}

class _ShadowProfileBodyState extends ConsumerState<_ShadowProfileBody> {
  bool _busy = false;
  bool _retrying = false;
  String? _error;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final async = ref.watch(threadControllerProvider(widget.threadId));
    final data = async.value ?? widget.initial;
    final state = shadowProfileStateFor(data);
    final currentUserId = _currentUserId();
    final shadow = data.isOwnerShadow
        ? threadOwnerShadow(data, currentUserId)
        : threadCounterpartShadow(data, currentUserId);
    final ownerName = data.isOwnerShadow
        ? threadOwnerName(data, currentUserId, l10n)
        : threadFriendName(data, currentUserId, l10n);
    final shadowName = _shadowName(data, shadow, l10n);
    final actsFor = l10n.threadProfileActsFor(ownerName);
    final automated = data.isOwnerShadow
        ? l10n.threadProfileAutomatedOwner
        : l10n.threadProfileAutomatedFriend(shadowName, ownerName);
    final failed =
        state == ShadowProfileState.error ||
        (async.hasError && async.value == null);

    return Flexible(
      child: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          mainAxisSize: MainAxisSize.min,
          children: [
            Semantics(
              container: true,
              label: '$shadowName. $actsFor. $automated',
              child: ExcludeSemantics(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    _IdentityBlock(shadowName: shadowName, actsFor: actsFor),
                    SizedBox(height: context.umbraSpace.space3),
                    UmbraInlineNotice(
                      message: automated,
                      tone: UmbraNoticeTone.info,
                      icon: Icons.smart_toy_outlined,
                    ),
                  ],
                ),
              ),
            ),
            if (failed) ...[
              SizedBox(height: context.umbraSpace.space4),
              UmbraErrorState(
                headline: l10n.threadProfileErrorTitle,
                body: l10n.threadProfileErrorBody(shadowName),
                retryLabel: l10n.threadActionRetry,
                onRetry: _retrying ? null : _retry,
              ),
            ] else ...[
              ..._stateNotice(context, state, l10n),
              if (data.isOwnerShadow)
                _actions(context, [
                  _row(
                    context,
                    icon: Icons.record_voice_over_outlined,
                    title: l10n.threadProfileVoiceSettings,
                    subtitle: l10n.threadProfileVoiceSettingsBody,
                    onTap: _busy ? null : _openVoiceSettings,
                  ),
                ])
              else
                _actions(context, [
                  _row(
                    context,
                    icon: Icons.flag_outlined,
                    title: l10n.threadReport,
                    onTap: _busy ? null : _report,
                  ),
                  if (state == ShadowProfileState.friend ||
                      state == ShadowProfileState.blocked ||
                      state == ShadowProfileState.consentNone)
                    _row(
                      context,
                      icon: data.block == null
                          ? Icons.block
                          : Icons.lock_open_outlined,
                      title: data.block == null
                          ? l10n.threadBlockMenu(ownerName)
                          : l10n.threadUnblockMenu(ownerName),
                      onTap: _busy ? null : _blockOrUnblock,
                    ),
                  if (_canWithdraw(state, data))
                    _row(
                      context,
                      icon: Icons.link_off,
                      title: l10n.threadWithdraw,
                      onTap: _busy ? null : _withdraw,
                    ),
                ]),
            ],
            if (_error != null) ...[
              SizedBox(height: context.umbraSpace.space3),
              UmbraInlineNotice(
                message: _error!,
                tone: UmbraNoticeTone.danger,
                liveRegion: true,
                actionLabel: l10n.threadActionDismiss,
                onAction: () => setState(() => _error = null),
              ),
            ],
          ],
        ),
      ),
    );
  }

  String _currentUserId() =>
      ref.read(sessionStateProvider).value?.user?.id ?? '';

  String _shadowName(
    ThreadData data,
    ThreadShadow? shadow,
    AppLocalizations l10n,
  ) {
    final name = shadow?.name.trim() ?? '';
    if (name.isNotEmpty) {
      return name;
    }
    return data.isOwnerShadow ? l10n.threadYourShadow : l10n.threadAgentBadge;
  }

  /// The note a variant carries above its actions (Screen 8 Shadow profile
  /// Ended, Unavailable).
  List<Widget> _stateNotice(
    BuildContext context,
    ShadowProfileState state,
    AppLocalizations l10n,
  ) {
    final message = switch (state) {
      ShadowProfileState.ended => l10n.threadProfileEnded,
      ShadowProfileState.unavailable => l10n.threadProfileUnavailable,
      _ => null,
    };
    if (message == null) {
      return const [];
    }
    return [
      SizedBox(height: context.umbraSpace.space4),
      UmbraInlineNotice(
        message: message,
        tone: state == ShadowProfileState.unavailable
            ? UmbraNoticeTone.warning
            : UmbraNoticeTone.neutral,
        icon: state == ShadowProfileState.unavailable
            ? Icons.block
            : Icons.link_off,
      ),
    ];
  }

  Widget _actions(BuildContext context, List<Widget> rows) {
    if (rows.isEmpty) {
      return const SizedBox.shrink();
    }
    return Padding(
      padding: EdgeInsets.only(top: context.umbraSpace.space4),
      child: UmbraSurface(
        tone: UmbraSurfaceTone.secondary,
        child: Column(mainAxisSize: MainAxisSize.min, children: rows),
      ),
    );
  }

  Widget _row(
    BuildContext context, {
    required IconData icon,
    required String title,
    String? subtitle,
    VoidCallback? onTap,
  }) {
    final colors = context.umbraColors;
    final sizing = context.umbraSize;
    return UmbraListRow(
      leading: Icon(icon, size: sizing.iconMd, color: colors.dusk700),
      title: title,
      subtitle: subtitle,
      trailing: _busy
          ? SizedBox(
              width: sizing.iconSm,
              height: sizing.iconSm,
              child: const CircularProgressIndicator(),
            )
          : Icon(
              Icons.chevron_right,
              size: sizing.iconMd,
              color: colors.textSecondary,
            ),
      onTap: onTap,
      showDivider: true,
    );
  }

  bool _canWithdraw(ShadowProfileState state, ThreadData data) {
    if (data.friendship == null || data.consentEnded) {
      return false;
    }
    return state == ShadowProfileState.friend ||
        state == ShadowProfileState.blocked ||
        state == ShadowProfileState.unavailable;
  }

  Future<void> _retry() async {
    setState(() {
      _retrying = true;
      _error = null;
    });
    final recovered = await ref
        .read(threadControllerProvider(widget.threadId).notifier)
        .retryProfileContact();
    if (!mounted) {
      return;
    }
    setState(() {
      _retrying = false;
      if (!recovered) {
        _error = AppLocalizations.of(context).threadProfileRetryFailed;
      }
    });
  }

  Future<void> _report() async {
    await ThreadReportDialog.show(context, threadId: widget.threadId);
  }

  Future<void> _blockOrUnblock() async {
    final l10n = AppLocalizations.of(context);
    final data =
        ref.read(threadControllerProvider(widget.threadId)).value ??
        widget.initial;
    final controller = ref.read(
      threadControllerProvider(widget.threadId).notifier,
    );
    if (data.block != null) {
      setState(() {
        _busy = true;
        _error = null;
      });
      final result = await controller.unblockPerson();
      if (!mounted) {
        return;
      }
      if (result.failure != null) {
        setState(() {
          _busy = false;
          _error = failureMessage(l10n, result.failure!);
        });
        return;
      }
      Navigator.of(context).pop();
      return;
    }
    final saved = await ThreadBlockDialog.show(
      context,
      threadId: widget.threadId,
      name: threadFriendName(data, _currentUserId(), l10n),
    );
    if (saved == true && mounted) {
      Navigator.of(context).pop();
    }
  }

  Future<void> _withdraw() async {
    final l10n = AppLocalizations.of(context);
    final confirmed = await UmbraDialog.show(
      context,
      title: l10n.threadWithdrawTitle,
      content: Text(l10n.threadWithdrawBody),
      cancelLabel: l10n.threadWithdrawCancel,
      confirmLabel: l10n.threadWithdrawConfirm,
      destructive: true,
    );
    if (confirmed != true || !mounted) {
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    final result = await ref
        .read(threadControllerProvider(widget.threadId).notifier)
        .withdrawConsent();
    if (!mounted) {
      return;
    }
    if (result.failure != null) {
      setState(() {
        _busy = false;
        _error = failureMessage(l10n, result.failure!);
      });
      return;
    }
    Navigator.of(context).pop();
  }

  void _openVoiceSettings() {
    final router = GoRouter.maybeOf(context);
    Navigator.of(context).pop();
    router?.push(SettingsRoutes.settings);
  }
}

class _IdentityBlock extends StatelessWidget {
  const _IdentityBlock({required this.shadowName, required this.actsFor});

  final String shadowName;
  final String actsFor;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    return Row(
      children: [
        Container(
          width: sizing.iconLg * 2,
          height: sizing.iconLg * 2,
          alignment: Alignment.center,
          decoration: BoxDecoration(
            color: colors.dusk100,
            shape: BoxShape.circle,
          ),
          child: Icon(
            Icons.smart_toy_outlined,
            size: sizing.iconLg,
            color: colors.dusk700,
          ),
        ),
        SizedBox(width: spacing.space3),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                shadowName,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: type.heading2.copyWith(color: colors.textPrimary),
              ),
              SizedBox(height: spacing.space1),
              Text(
                actsFor,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: type.body.copyWith(color: colors.textSecondary),
              ),
            ],
          ),
        ),
      ],
    );
  }
}
