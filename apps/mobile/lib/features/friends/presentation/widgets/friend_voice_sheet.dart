import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/api/api_failure.dart';
import '../../../../core/connectivity/connectivity_monitor.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../../settings/data/voice_format.dart';
import '../../../settings/data/voice_models.dart';
import '../../../settings/presentation/widgets/voice_controls.dart';
import '../../controllers/friends_controller.dart';
import '../../data/friends_models.dart';
import '../../data/friends_providers.dart';

/// The outcome the Friends screen maps to its notice after the sheet closes.
class FriendVoiceOutcome {
  const FriendVoiceOutcome({required this.result, this.removed = false});

  final FriendsWriteResult result;
  final bool removed;
}

/// The Screen 9 Friend voice sheet (FEAT-013).
///
/// It inherits the shadow voice until the owner saves a voice for this friend,
/// then saves or removes the override. Every declared state is composed here:
/// Inherit, Open, Saving, Error, and the preview's Model unavailable state.
class FriendVoiceSheet extends ConsumerStatefulWidget {
  const FriendVoiceSheet({super.key, required this.item, this.initialOverride});

  final FriendshipListItem item;

  /// The override the Friends list already read, so the sheet opens on the
  /// saved values without a blank frame.
  final FriendshipVoiceEntity? initialOverride;

  static Future<FriendVoiceOutcome?> show(
    BuildContext context, {
    required FriendshipListItem item,
    FriendshipVoiceEntity? initialOverride,
  }) {
    final l10n = AppLocalizations.of(context);
    return UmbraSheet.show<FriendVoiceOutcome>(
      context,
      title: l10n.friendsVoiceTitle(item.counterpart.displayName),
      subtitle: l10n.friendsVoiceSubtitle,
      child: Flexible(
        child: FriendVoiceSheet(item: item, initialOverride: initialOverride),
      ),
    );
  }

  @override
  ConsumerState<FriendVoiceSheet> createState() => _FriendVoiceSheetState();
}

class _FriendVoiceSheetState extends ConsumerState<FriendVoiceSheet> {
  late VoiceSettings _voice;
  VoicePreviewState _preview = const VoicePreviewState.loading();
  FriendshipVoiceEntity? _override;
  bool _loading = true;
  bool _loadFailed = false;
  bool _saving = false;
  bool _saveFailed = false;
  bool _removeFailed = false;
  int _previewRequest = 0;

  String get _friendshipId => widget.item.friendship.id;

  @override
  void initState() {
    super.initState();
    _override = widget.initialOverride;
    _voice = widget.initialOverride?.voice ?? VoiceSettings.defaults;
    _load();
  }

  /// Reads the caller's override and the shadow voice together, so the Inherit
  /// state shows the voice the friend actually follows (Screen 9 Friend voice
  /// sheet Inherit).
  Future<void> _load() async {
    setState(() {
      _loading = true;
      _loadFailed = false;
    });
    try {
      final api = ref.read(friendsApiProvider);
      final results = await Future.wait<Object?>([
        api.getFriendshipVoice(_friendshipId),
        api.getShadowVoice(),
      ]);
      if (!mounted) {
        return;
      }
      final override = results[0] as FriendshipVoiceEntity?;
      final shadowVoice = results[1]! as VoiceSettings;
      setState(() {
        _override = override;
        _voice = override?.voice ?? shadowVoice;
        _loading = false;
      });
      _requestPreview();
    } on ApiException {
      if (!mounted) {
        return;
      }
      setState(() {
        _loading = false;
        _loadFailed = true;
      });
    }
  }

  void _change(VoiceSettings next) {
    setState(() {
      _voice = next;
      _saveFailed = false;
      _removeFailed = false;
    });
    _requestPreview();
  }

  Future<void> _requestPreview() async {
    final request = ++_previewRequest;
    setState(() => _preview = const VoicePreviewState.loading());
    VoicePreview? generated;
    try {
      generated = await ref.read(friendsApiProvider).previewVoice(_voice);
    } on ApiException {
      generated = null;
    }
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
      _saveFailed = false;
      _removeFailed = false;
    });
    final result = await ref
        .read(friendsControllerProvider.notifier)
        .saveFriendshipVoice(friendshipId: _friendshipId, voice: _voice);
    if (!mounted) {
      return;
    }
    if (result.status == FriendsWriteStatus.failure) {
      setState(() {
        _saving = false;
        _saveFailed = true;
      });
      return;
    }
    Navigator.of(context).pop(FriendVoiceOutcome(result: result));
  }

  Future<void> _useDefault() async {
    if (_saving) {
      return;
    }
    setState(() {
      _saving = true;
      _saveFailed = false;
      _removeFailed = false;
    });
    final result = await ref
        .read(friendsControllerProvider.notifier)
        .removeFriendshipVoice(_friendshipId);
    if (!mounted) {
      return;
    }
    if (result.status == FriendsWriteStatus.failure) {
      setState(() {
        _saving = false;
        _removeFailed = true;
      });
      return;
    }
    Navigator.of(context)
        .pop(FriendVoiceOutcome(result: result, removed: true));
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    if (_loading) {
      return Semantics(
        container: true,
        label: l10n.friendsVoiceLoading,
        child: const ExcludeSemantics(child: _VoiceSheetSkeleton()),
      );
    }

    if (_loadFailed) {
      return UmbraErrorState(
        headline: l10n.friendsVoiceTitle(widget.item.counterpart.displayName),
        body: l10n.friendsVoiceLoadError,
        retryLabel: l10n.retryLabel,
        onRetry: _load,
      );
    }

    final offline = ref.watch(isOnlineProvider) == false;
    final canAct = !_saving && !offline;
    final hasOverride = _override != null;

    return SingleChildScrollView(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            hasOverride
                ? l10n.friendsVoiceOverrideNote(
                    widget.item.counterpart.displayName,
                  )
                : l10n.friendsVoiceInheritNote(
                    widget.item.counterpart.displayName,
                  ),
            style: context.umbraType.body.copyWith(
              color: context.umbraColors.textSecondary,
            ),
          ),
          SizedBox(height: spacing.space4),
          VoiceControls(voice: _voice, enabled: canAct, onChanged: _change),
          SizedBox(height: spacing.space4),
          VoicePreviewCard(state: _preview),
          if (_saveFailed) ...[
            SizedBox(height: spacing.space3),
            UmbraInlineNotice(
              message: l10n.friendsVoiceError,
              tone: UmbraNoticeTone.danger,
              liveRegion: true,
            ),
          ],
          if (_removeFailed) ...[
            SizedBox(height: spacing.space3),
            UmbraInlineNotice(
              message: l10n.friendsVoiceRemoveError,
              tone: UmbraNoticeTone.danger,
              liveRegion: true,
            ),
          ],
          if (offline) ...[
            SizedBox(height: spacing.space3),
            Text(
              l10n.friendsVoiceOffline,
              style: context.umbraType.caption.copyWith(
                color: context.umbraColors.textSecondary,
              ),
            ),
          ],
          SizedBox(height: spacing.space5),
          Wrap(
            alignment: WrapAlignment.end,
            spacing: spacing.space3,
            runSpacing: spacing.space2,
            children: [
              if (hasOverride)
                UmbraButton(
                  label: l10n.friendsVoiceUseDefault,
                  variant: UmbraButtonVariant.ghost,
                  onPressed: canAct ? _useDefault : null,
                ),
              UmbraButton(
                label: l10n.friendsVoiceSave,
                loading: _saving,
                onPressed: canAct ? _save : null,
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _VoiceSheetSkeleton extends StatelessWidget {
  const _VoiceSheetSkeleton();

  @override
  Widget build(BuildContext context) {
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        UmbraSkeleton(height: spacing.space3),
        SizedBox(height: spacing.space4),
        for (var index = 0; index < 4; index++) ...[
          UmbraSkeleton(
            height: spacing.space3,
            width: spacing.space8,
            borderRadius: UmbraRadii.sm,
          ),
          SizedBox(height: spacing.space2),
          UmbraSkeleton(
            height: sizing.buttonHeight,
            borderRadius: UmbraRadii.full,
          ),
          SizedBox(height: spacing.space3),
        ],
        UmbraSkeleton(height: sizing.buttonHeight, borderRadius: UmbraRadii.md),
      ],
    );
  }
}
