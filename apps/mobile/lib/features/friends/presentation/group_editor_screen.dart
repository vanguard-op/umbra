import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/group_editor_controller.dart';
import '../data/friend_group_format.dart';
import '../friends_routes.dart';
import 'widgets/group_delete_dialog.dart';
import 'widgets/group_member_rows.dart';
import 'widgets/group_skeletons.dart';

/// Screen 26: name one group, choose its members from accepted friends, and
/// delete it (FEAT-005, Flow 10).
///
/// The member list and each member's connection state own the screen; the
/// name field, the add action, and the delete treatment stay quieter. The
/// screen owns the typed name and the write feedback;
/// [GroupEditorController] owns the reads and writes.
class GroupEditorScreen extends ConsumerStatefulWidget {
  const GroupEditorScreen({super.key, required this.groupId});

  final String groupId;

  @override
  ConsumerState<GroupEditorScreen> createState() => _GroupEditorScreenState();
}

class _GroupEditorScreenState extends ConsumerState<GroupEditorScreen> {
  final _nameController = TextEditingController();
  bool _seeded = false;
  bool _nameTouched = false;
  bool _savingName = false;
  bool _nameSaved = false;
  bool _nameFailed = false;
  bool _renameConflict = false;
  String? _busyRemovingId;
  _GroupNotice? _notice;

  @override
  void dispose() {
    _nameController.dispose();
    super.dispose();
  }

  void _seedIfNeeded(FriendGroupEditorData data) {
    if (_seeded) {
      return;
    }
    final group = data.group;
    if (group == null) {
      return;
    }
    _seeded = true;
    _nameController.text = group.name;
  }

  void _leaveEditor() {
    if (context.canPop()) {
      context.pop();
    } else {
      context.go(FriendsRoutes.groups);
    }
  }

  GroupNameCheck _nameCheck(FriendGroupEditorData data) => checkGroupName(
    _nameController.text,
    takenNames: [
      for (final group in data.groups)
        if (group.id != widget.groupId) group.name,
    ],
  );

  Future<void> _saveName(FriendGroupEditorData data) async {
    final check = _nameCheck(data);
    if (!check.isValid || data.offline || _savingName) {
      return;
    }
    setState(() {
      _nameTouched = true;
      _savingName = true;
      _nameSaved = false;
      _nameFailed = false;
      _renameConflict = false;
    });
    final result = await ref
        .read(groupEditorControllerProvider(widget.groupId).notifier)
        .rename(_nameController.text);
    if (!mounted) {
      return;
    }
    setState(() {
      _savingName = false;
      switch (result.status) {
        case GroupWriteStatus.success:
          _nameSaved = true;
        case GroupWriteStatus.conflict:
          _renameConflict = true;
        case GroupWriteStatus.failure:
          _nameFailed = true;
      }
    });
  }

  Future<void> _removeMember(GroupMemberView member) async {
    if (_busyRemovingId != null) {
      return;
    }
    final name =
        member.displayName ??
        AppLocalizations.of(context).groupEditorFormerFriend;
    setState(() => _busyRemovingId = member.member.userId);
    final result = await ref
        .read(groupEditorControllerProvider(widget.groupId).notifier)
        .removeMember(member.member.userId);
    if (!mounted) {
      return;
    }
    final l10n = AppLocalizations.of(context);
    setState(() {
      _busyRemovingId = null;
      _notice = _GroupNotice(
        message: result.status == GroupWriteStatus.success
            ? l10n.groupEditorRemoveSaved(name)
            : l10n.groupEditorRemoveError,
        tone: result.status == GroupWriteStatus.success
            ? UmbraNoticeTone.success
            : UmbraNoticeTone.danger,
      );
    });
  }

  Future<void> _addMember(FriendGroupEditorData data) async {
    final added = await AddMemberSheet.show(
      context,
      friends: data.addable,
      onAdd: (userId) => ref
          .read(groupEditorControllerProvider(widget.groupId).notifier)
          .addMember(userId),
    );
    if (added == null || !mounted) {
      return;
    }
    final l10n = AppLocalizations.of(context);
    setState(
      () => _notice = _GroupNotice(
        message: l10n.groupEditorAddSaved(added.counterpart.displayName),
        tone: UmbraNoticeTone.success,
      ),
    );
  }

  Future<void> _deleteGroup(FriendGroupEditorData data) async {
    final group = data.group;
    if (group == null) {
      return;
    }
    final deleted = await GroupDeleteDialog.show(
      context,
      groupId: widget.groupId,
      groupName: group.name,
      memberCount: data.members.length,
      ruleCount: data.groupRuleCount,
    );
    if (deleted == true && mounted) {
      _leaveEditor();
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final async = ref.watch(groupEditorControllerProvider(widget.groupId));
    final group = async.asData?.value.group;

    return UmbraScaffold(
      appBar: UmbraAppBar(
        title: group?.name ?? l10n.groupEditorTitle,
        backTooltip: l10n.groupEditorBack,
      ),
      body: async.when(
        loading: () => _EditorFrame(child: const GroupEditorSkeleton()),
        error: (error, stack) => _EditorFrame(
          child: UmbraErrorState(
            headline: l10n.groupEditorLoadError,
            body: l10n.groupEditorIntro,
            retryLabel: l10n.retryLabel,
            onRetry: () => ref
                .read(groupEditorControllerProvider(widget.groupId).notifier)
                .retry(),
          ),
        ),
        data: (data) {
          if (data.missing) {
            return _EditorFrame(
              child: UmbraEmptyState(
                icon: Icons.group_off_outlined,
                headline: l10n.groupEditorMissingTitle,
                body: l10n.groupEditorMissingBody,
                actionLabel: l10n.groupEditorBackGroups,
                onAction: _leaveEditor,
              ),
            );
          }
          if (data.failed || data.group == null) {
            return _EditorFrame(
              child: UmbraErrorState(
                headline: l10n.groupEditorLoadError,
                body: l10n.groupEditorIntro,
                retryLabel: l10n.retryLabel,
                onRetry: () => ref
                    .read(
                      groupEditorControllerProvider(widget.groupId).notifier,
                    )
                    .retry(),
              ),
            );
          }
          _seedIfNeeded(data);
          return _EditorFrame(child: _buildForm(context, data));
        },
      ),
    );
  }

  Widget _buildForm(BuildContext context, FriendGroupEditorData data) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final wide =
        context.umbra.deviceClass == UmbraDeviceClass.tablet ||
        context.umbra.deviceClass == UmbraDeviceClass.desktop;

    final check = _nameCheck(data);
    final nameText = _nameController.text.trim();
    final fieldError = _renameConflict
        ? l10n.groupEditorRenameConflict
        : _nameTouched && !check.isValid
        ? groupNameErrorText(l10n, check)
        : null;
    final canSaveName =
        !data.offline &&
        !_savingName &&
        check.isValid &&
        nameText != data.group?.name;

    final offlineNotice = data.offline
        ? UmbraInlineNotice(
            message: l10n.groupEditorOffline,
            tone: UmbraNoticeTone.warning,
            icon: Icons.cloud_off_outlined,
            liveRegion: true,
          )
        : null;
    final actionNotice = _notice == null
        ? null
        : UmbraInlineNotice(
            message: _notice!.message,
            tone: _notice!.tone,
            liveRegion: true,
            actionLabel: l10n.threadActionDismiss,
            onAction: () => setState(() => _notice = null),
          );

    final namePane = _NamePane(
      controller: _nameController,
      fieldError: fieldError,
      saving: _savingName,
      saved: _nameSaved,
      failed: _nameFailed,
      canSave: canSaveName,
      offline: data.offline,
      onChanged: () => setState(() {
        _nameTouched = true;
        _nameSaved = false;
        _nameFailed = false;
        _renameConflict = false;
      }),
      onSave: () => _saveName(data),
    );
    final deleteAction = UmbraButton(
      label: l10n.groupEditorDelete,
      icon: Icons.delete_outline,
      variant: UmbraButtonVariant.ghost,
      onPressed: data.offline || _savingName ? null : () => _deleteGroup(data),
    );

    final membersPane = _MembersPane(
      data: data,
      busyRemovingId: _busyRemovingId,
      onAdd: () => _addMember(data),
      onRemove: _removeMember,
    );

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (offlineNotice != null) ...[
          offlineNotice,
          SizedBox(height: spacing.space4),
        ],
        if (actionNotice != null) ...[
          actionNotice,
          SizedBox(height: spacing.space4),
        ],
        if (wide)
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                flex: 2,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    namePane,
                    SizedBox(height: spacing.space6),
                    deleteAction,
                  ],
                ),
              ),
              SizedBox(width: spacing.space6),
              Expanded(flex: 3, child: membersPane),
            ],
          )
        else ...[
          namePane,
          SizedBox(height: spacing.space6),
          membersPane,
          SizedBox(height: spacing.space6),
          deleteAction,
        ],
      ],
    );
  }
}

class _GroupNotice {
  const _GroupNotice({required this.message, required this.tone});

  final String message;
  final UmbraNoticeTone tone;
}

class _EditorFrame extends StatelessWidget {
  const _EditorFrame({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    final spacing = context.umbraSpace;
    return SingleChildScrollView(
      padding: EdgeInsets.symmetric(
        horizontal: spacing.space5,
        vertical: spacing.space4,
      ),
      child: Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: spacing.space8 * 13),
          child: child,
        ),
      ),
    );
  }
}

class _NamePane extends StatelessWidget {
  const _NamePane({
    required this.controller,
    required this.fieldError,
    required this.saving,
    required this.saved,
    required this.failed,
    required this.canSave,
    required this.offline,
    required this.onChanged,
    required this.onSave,
  });

  final TextEditingController controller;
  final String? fieldError;
  final bool saving;
  final bool saved;
  final bool failed;
  final bool canSave;
  final bool offline;
  final VoidCallback onChanged;
  final VoidCallback onSave;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          l10n.groupEditorIntro,
          style: type.body.copyWith(color: colors.textSecondary),
        ),
        SizedBox(height: spacing.space4),
        UmbraField(
          label: l10n.groupEditorNameLabel,
          errorText: fieldError,
          controller: controller,
          enabled: !offline && !saving,
          maxLength: friendGroupNameMaxLength,
          textInputAction: TextInputAction.done,
          onChanged: (_) => onChanged(),
          onSubmitted: (_) => canSave ? onSave() : null,
        ),
        SizedBox(height: spacing.space2),
        Align(
          alignment: Alignment.centerLeft,
          child: UmbraButton(
            label: l10n.groupEditorSaveName,
            variant: UmbraButtonVariant.secondary,
            loading: saving,
            onPressed: canSave ? onSave : null,
          ),
        ),
        if (saved) ...[
          SizedBox(height: spacing.space3),
          UmbraInlineNotice(
            message: l10n.groupEditorNameSaved,
            tone: UmbraNoticeTone.success,
            liveRegion: true,
          ),
        ],
        if (failed) ...[
          SizedBox(height: spacing.space3),
          UmbraInlineNotice(
            message: l10n.groupEditorNameSaveError,
            tone: UmbraNoticeTone.danger,
            liveRegion: true,
            actionLabel: l10n.retryLabel,
            onAction: onSave,
          ),
        ],
      ],
    );
  }
}

class _MembersPane extends StatelessWidget {
  const _MembersPane({
    required this.data,
    required this.busyRemovingId,
    required this.onAdd,
    required this.onRemove,
  });

  final FriendGroupEditorData data;
  final String? busyRemovingId;
  final VoidCallback onAdd;
  final ValueChanged<GroupMemberView> onRemove;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final members = data.members;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.center,
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    l10n.groupEditorMembersHeading,
                    style: type.heading2.copyWith(color: colors.textPrimary),
                  ),
                  SizedBox(height: spacing.space1),
                  Text(
                    l10n.groupEditorMembersCount(members.length),
                    style: type.body.copyWith(color: colors.textSecondary),
                  ),
                ],
              ),
            ),
            if (members.isNotEmpty) ...[
              SizedBox(width: spacing.space3),
              UmbraButton(
                label: l10n.groupEditorAddMember,
                icon: Icons.person_add_alt_1_outlined,
                variant: UmbraButtonVariant.secondary,
                onPressed: data.offline ? null : onAdd,
              ),
            ],
          ],
        ),
        SizedBox(height: spacing.space4),
        if (members.isEmpty)
          UmbraEmptyState(
            compact: true,
            icon: Icons.group_outlined,
            headline: l10n.groupEditorMemberEmptyTitle,
            body: l10n.groupEditorMemberEmptyBody,
            actionLabel: data.offline ? null : l10n.groupEditorAddMember,
            onAction: data.offline ? null : onAdd,
          )
        else
          for (var index = 0; index < members.length; index++)
            GroupMemberRow(
              member: members[index],
              busy:
                  data.offline ||
                  busyRemovingId == members[index].member.userId,
              onRemove: () => onRemove(members[index]),
              showDivider: index < members.length - 1,
            ),
      ],
    );
  }
}
