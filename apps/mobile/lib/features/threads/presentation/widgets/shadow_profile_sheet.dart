import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/session/session_providers.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../friends/data/friends_models.dart';
import '../../../friends/presentation/widgets/friend_voice_sheet.dart';
import '../../../settings/data/voice_format.dart';
import '../../../settings/data/voice_models.dart';
import '../../../settings/settings_routes.dart';
import '../../controllers/thread_controller.dart';
import '../../data/thread_models.dart';
import '../../data/thread_selection.dart';
import '../thread_format.dart';

/// Screen 8's shadow profile (Screen 8 Shadow profile; FEAT-009).
///
/// It names the shadow and the owner it acts for, states that the shadow is an
/// automated agent, and shows the consent the friendship carries and the voice
/// the shadow uses in this conversation. Moderation lives only in the thread
/// menu, so no Report, Block, or Withdraw action appears here.
abstract final class ShadowProfileSheet {
  static Future<void> show(
    BuildContext context, {
    required String threadId,
    required ThreadData data,
    String? shadowId,
  }) {
    final l10n = AppLocalizations.of(context);
    return UmbraSheet.show<void>(
      context,
      title: l10n.threadProfileTitle,
      child: _ShadowProfileBody(
        threadId: threadId,
        initial: data,
        shadowId: shadowId,
      ),
    );
  }
}

class _ShadowProfileBody extends ConsumerStatefulWidget {
  const _ShadowProfileBody({
    required this.threadId,
    required this.initial,
    this.shadowId,
  });

  final String threadId;

  /// The shadow whose profile the reader opened. Null keeps the app bar's
  /// default: the counterpart in a friend thread, the owner's own shadow in a
  /// session (Screen 28 Message header; FEAT-009).
  final String? shadowId;

  /// The thread as it stood when the sheet opened. The sheet keeps naming the
  /// shadow and owner from it if the live read drops out.
  final ThreadData initial;

  @override
  ConsumerState<_ShadowProfileBody> createState() => _ShadowProfileBodyState();
}

class _ShadowProfileBodyState extends ConsumerState<_ShadowProfileBody> {
  bool _retrying = false;
  String? _error;
  String? _note;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final async = ref.watch(threadControllerProvider(widget.threadId));
    final data = async.value ?? widget.initial;
    final state = shadowProfileStateFor(data);
    final currentUserId = _currentUserId();
    final shadow = widget.shadowId != null
        ? threadShadowFor(widget.shadowId, data)
        : data.isOwnerShadow
        ? threadOwnerShadow(data, currentUserId)
        : threadCounterpartShadow(data, currentUserId);
    // The owner's own shadow opened from a friend thread is still the owner's
    // shadow: it has no friendship consent to name and its voice is the
    // owner's, not the friend override (Screen 28 Shadow profile; FEAT-009).
    final ownShadow =
        shadow?.userId == currentUserId ||
        (shadow == null && data.isOwnerShadow);
    final owner = threadUserFor(shadow?.userId, data);
    final ownerName =
        owner?.displayName ??
        (data.isOwnerShadow
            ? threadOwnerName(data, currentUserId, l10n)
            : threadFriendName(data, currentUserId, l10n));
    final shadowName = _shadowName(data, shadow, l10n, ownShadow: ownShadow);
    final actsFor = l10n.threadProfileActsFor(ownerName);
    final automated = ownShadow
        ? l10n.threadProfileAutomatedOwner
        : l10n.threadProfileAutomatedFriend(shadowName, ownerName);
    final failed =
        state == ShadowProfileState.error ||
        (async.hasError && async.value == null);
    final ended = state == ShadowProfileState.ended || data.friendshipEnded;
    final rows = failed
        ? const <Widget>[]
        : _rows(
            context,
            data,
            shadow,
            currentUserId,
            l10n,
            ownShadow: ownShadow,
            ended: ended,
          );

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
              ..._stateNotice(context, state, ended, l10n),
              if (rows.isNotEmpty) _surface(context, rows),
            ],
            if (_note != null) ...[
              SizedBox(height: context.umbraSpace.space3),
              UmbraInlineNotice(
                message: _note!,
                tone: UmbraNoticeTone.success,
                liveRegion: true,
                actionLabel: l10n.threadActionDismiss,
                onAction: () => setState(() => _note = null),
              ),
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
    AppLocalizations l10n, {
    required bool ownShadow,
  }) {
    final name = shadow?.name.trim() ?? '';
    if (name.isNotEmpty) {
      return name;
    }
    return ownShadow ? l10n.threadYourShadow : l10n.threadAgentBadge;
  }

  /// The consent state and voice the profile carries (Screen 8 Shadow
  /// profile). A friend thread names the consent it was granted; an owner
  /// shadow has no friendship and offers the owner's own voice instead.
  List<Widget> _rows(
    BuildContext context,
    ThreadData data,
    ThreadShadow? shadow,
    String currentUserId,
    AppLocalizations l10n, {
    required bool ownShadow,
    required bool ended,
  }) {
    final rows = <Widget>[];
    final friendship = data.friendship;
    final showConsent = !ownShadow && friendship != null && !ended;
    final showVoice = ownShadow || (friendship != null && !ended);

    if (showConsent) {
      rows.add(
        _consentRow(
          context,
          l10n,
          _consentLabel(l10n, friendship.shadowConsent),
          showDivider: showVoice,
        ),
      );
    }
    if (showVoice) {
      rows.add(
        _voiceRow(
          context,
          data,
          shadow,
          currentUserId,
          l10n,
          ownShadow: ownShadow,
        ),
      );
    }
    return rows;
  }

  String _consentLabel(AppLocalizations l10n, String consent) {
    return switch (consent) {
      'none' => l10n.consentBadgeNone,
      'persistent' => l10n.consentBadgePersistent,
      _ => l10n.consentBadgeOneTime,
    };
  }

  Widget _surface(BuildContext context, List<Widget> rows) {
    return Padding(
      padding: EdgeInsets.only(top: context.umbraSpace.space4),
      child: UmbraSurface(
        tone: UmbraSurfaceTone.secondary,
        child: Column(mainAxisSize: MainAxisSize.min, children: rows),
      ),
    );
  }

  Widget _consentRow(
    BuildContext context,
    AppLocalizations l10n,
    String consent, {
    required bool showDivider,
  }) {
    final colors = context.umbraColors;
    final sizing = context.umbraSize;
    return UmbraListRow(
      leading: Icon(
        Icons.verified_user_outlined,
        size: sizing.iconMd,
        color: colors.dusk700,
      ),
      title: l10n.threadProfileConsentTitle,
      subtitle: consent,
      showDivider: showDivider,
    );
  }

  Widget _voiceRow(
    BuildContext context,
    ThreadData data,
    ThreadShadow? shadow,
    String currentUserId,
    AppLocalizations l10n, {
    required bool ownShadow,
  }) {
    final colors = context.umbraColors;
    final sizing = context.umbraSize;
    final voice = ownShadow
        ? shadow?.voice
        : data.voiceOverride ?? shadow?.voice;
    final title = ownShadow
        ? l10n.threadProfileYourVoice
        : l10n.threadProfileYourVoiceWith(
            threadFriendName(data, currentUserId, l10n),
          );
    return UmbraListRow(
      leading: Icon(
        Icons.record_voice_over_outlined,
        size: sizing.iconMd,
        color: colors.dusk700,
      ),
      title: title,
      subtitle: _voiceLine(
        l10n,
        voice,
        ownerShadow: data.isOwnerShadow,
        hasOverride: data.voiceOverride != null,
      ),
      trailing: Icon(
        Icons.chevron_right,
        size: sizing.iconMd,
        color: colors.textSecondary,
      ),
      onTap: ownShadow
          ? _openVoiceSettings
          : () => _openFriendVoice(data, currentUserId),
    );
  }

  /// The settings entry and the voice it currently applies, in one supporting
  /// line so the sheet keeps the voice the thread body used to show.
  String _voiceLine(
    AppLocalizations l10n,
    VoiceSettings? voice, {
    required bool ownerShadow,
    required bool hasOverride,
  }) {
    final entry = l10n.threadProfileVoiceSettings;
    if (voice == null) {
      return entry;
    }
    final voiceName = ownerShadow || !hasOverride
        ? l10n.threadVoiceTitle(voiceToneLabel(l10n, voice.tone))
        : l10n.threadVoiceOverride(voiceToneLabel(l10n, voice.tone));
    // One short line; the trailing chevron already says it opens settings.
    return voiceName;
  }

  /// The note a variant carries above its rows (Screen 8 Shadow profile
  /// Ended, Unavailable).
  List<Widget> _stateNotice(
    BuildContext context,
    ShadowProfileState state,
    bool ended,
    AppLocalizations l10n,
  ) {
    final message = ended
        ? l10n.threadProfileEnded
        : switch (state) {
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

  /// Opens the Friend voice sheet for the friend behind this thread (Screen 8
  /// Shadow profile, Screen 9 Friend voice sheet; FEAT-013).
  Future<void> _openFriendVoice(ThreadData data, String currentUserId) async {
    final item = _friendItem(data, currentUserId);
    if (item == null) {
      return;
    }
    final outcome = await FriendVoiceSheet.show(
      context,
      item: item,
      initialOverride: null,
    );
    if (!mounted || outcome == null) {
      return;
    }
    final l10n = AppLocalizations.of(context);
    final name = item.counterpart.displayName;
    setState(
      () => _note = outcome.removed
          ? l10n.friendsVoiceDefaultSaved(name)
          : l10n.friendsVoiceSaved(name),
    );
    // Re-read the override so the row names the voice now in use.
    ref.invalidate(threadControllerProvider(widget.threadId));
  }

  /// The Friend voice sheet reads the friendship as Screen 9 holds it; the
  /// thread carries the same entity, so the profile maps it across.
  FriendshipListItem? _friendItem(ThreadData data, String currentUserId) {
    final friendship = data.friendship;
    final counterpart = counterpartFor(data.detail, currentUserId);
    if (friendship == null || counterpart == null) {
      return null;
    }
    return FriendshipListItem(
      friendship: FriendshipEntity(
        id: friendship.id,
        requesterId: friendship.requesterId,
        addresseeId: friendship.addresseeId,
        status: friendship.status,
        shadowConsent: friendship.shadowConsent,
        createdAt: friendship.createdAt,
        respondedAt: friendship.respondedAt,
      ),
      counterpart: FriendUserSummary(
        id: counterpart.id,
        displayName: counterpart.displayName,
      ),
    );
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
