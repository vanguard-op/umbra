import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../controllers/friends_controller.dart';
import '../../data/friends_format.dart';
import '../../data/friends_models.dart';
import 'consent_choice.dart';

/// The Screen 9 consent-scope sheet (FEAT-003).
///
/// The current scope is selected and each option states what it allows. None
/// says that open conversations close, because saving it withdraws contact.
/// Saving disables the choices and reports an inline error without closing the
/// sheet, so the previous scope stays in place until the server accepts the
/// change.
class FriendConsentSheet extends ConsumerStatefulWidget {
  const FriendConsentSheet({
    super.key,
    required this.item,
    required this.currentConsent,
  });

  final FriendshipListItem item;
  final String currentConsent;

  static Future<FriendsWriteResult?> show(
    BuildContext context, {
    required FriendshipListItem item,
  }) {
    return UmbraSheet.show<FriendsWriteResult>(
      context,
      title: AppLocalizations.of(context)
          .friendsConsentTitle(item.counterpart.displayName),
      subtitle: AppLocalizations.of(context).friendsConsentSubtitle,
      child: Flexible(
        child: FriendConsentSheet(
          item: item,
          currentConsent: item.friendship.shadowConsent,
        ),
      ),
    );
  }

  @override
  ConsumerState<FriendConsentSheet> createState() => _FriendConsentSheetState();
}

class _FriendConsentSheetState extends ConsumerState<FriendConsentSheet> {
  late String _selected;
  bool _saving = false;
  bool _failed = false;

  @override
  void initState() {
    super.initState();
    _selected = widget.currentConsent;
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final colors = context.umbraColors;

    return SingleChildScrollView(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            l10n.friendsConsentIntro(widget.item.counterpart.displayName),
            style: type.body.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: spacing.space4),
          ConsentChoice(
            selected: _selected,
            enabled: !_saving,
            scopes: const ['none', 'one_time', 'persistent'],
            descriptionFor: (l10n, scope) => scope == 'none'
                ? l10n.friendsConsentNoneDescription
                : consentChoiceDescription(l10n, scope),
            onChanged: (scope) => setState(() => _selected = scope),
          ),
          if (_failed) ...[
            SizedBox(height: spacing.space3),
            UmbraInlineNotice(
              message: l10n.friendsConsentError,
              tone: UmbraNoticeTone.danger,
              liveRegion: true,
            ),
          ],
          SizedBox(height: spacing.space5),
          Wrap(
            alignment: WrapAlignment.end,
            spacing: spacing.space3,
            runSpacing: spacing.space2,
            children: [
              UmbraButton(
                label: l10n.friendsConsentCancel,
                variant: UmbraButtonVariant.ghost,
                onPressed: _saving ? null : () => Navigator.of(context).pop(),
              ),
              UmbraButton(
                label: l10n.friendsConsentSave,
                loading: _saving,
                onPressed: _saving ? null : _save,
              ),
            ],
          ),
        ],
      ),
    );
  }

  Future<void> _save() async {
    if (_saving) {
      return;
    }
    setState(() {
      _saving = true;
      _failed = false;
    });
    final result = await ref
        .read(friendsControllerProvider.notifier)
        .changeConsent(
          friendshipId: widget.item.friendship.id,
          shadowConsent: _selected,
        );
    if (!mounted) {
      return;
    }
    if (result.status == FriendsWriteStatus.failure) {
      setState(() {
        _saving = false;
        _failed = true;
      });
      return;
    }
    Navigator.of(context).pop(result);
  }
}
