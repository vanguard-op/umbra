import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../home/data/home_models.dart';
import '../data/activity_providers.dart';

/// The composed Screen 16 read (FEAT-006, FEAT-008).
///
/// [notFound] is the contract's 404 answer and gets its own state; [failed] is
/// every other read failure. The undo flags track one submission so the screen
/// can show progress, success, and the recovery note after a rejection.
class ActionDetailData {
  const ActionDetailData({
    this.action,
    this.approvals = const [],
    this.failed = false,
    this.notFound = false,
    this.approvalsFailed = false,
    this.undoing = false,
    this.undoFailed = false,
    this.undoSucceeded = false,
  });

  final ActionEntity? action;
  final List<ApprovalEntity> approvals;
  final bool failed;
  final bool notFound;
  final bool approvalsFailed;
  final bool undoing;
  final bool undoFailed;
  final bool undoSucceeded;

  ActionDetailData copyWith({
    ActionEntity? action,
    List<ApprovalEntity>? approvals,
    bool? failed,
    bool? notFound,
    bool? approvalsFailed,
    bool? undoing,
    bool? undoFailed,
    bool? undoSucceeded,
  }) {
    return ActionDetailData(
      action: action ?? this.action,
      approvals: approvals ?? this.approvals,
      failed: failed ?? this.failed,
      notFound: notFound ?? this.notFound,
      approvalsFailed: approvalsFailed ?? this.approvalsFailed,
      undoing: undoing ?? this.undoing,
      undoFailed: undoFailed ?? this.undoFailed,
      undoSucceeded: undoSucceeded ?? this.undoSucceeded,
    );
  }
}

class ActionDetailController extends AsyncNotifier<ActionDetailData> {
  ActionDetailController(this.actionId);

  final String actionId;

  @override
  Future<ActionDetailData> build() async {
    final api = ref.read(activityApiProvider);

    ActionEntity action;
    try {
      action = await api.getAction(actionId);
    } on ApiException catch (error) {
      if (error.failure is NotFoundFailure) {
        return const ActionDetailData(notFound: true);
      }
      return const ActionDetailData(failed: true);
    }

    try {
      final approvals = await api.listApprovalsForAction(actionId);
      return ActionDetailData(action: action, approvals: approvals);
    } on ApiException {
      // The action still explains itself; only the supporting history failed.
      return ActionDetailData(action: action, approvalsFailed: true);
    }
  }

  /// Reloads the action and its approval history after a failure.
  Future<void> retry() async {
    state = const AsyncLoading();
    final next = await AsyncValue.guard(build);
    if (!ref.mounted) {
      return;
    }
    state = next;
  }

  /// Reverses the action. The action stays visible either way: a rejected undo
  /// only adds the recovery note the screen declares (Screen 16 Undo Failed).
  Future<void> undo() async {
    final current = state.value;
    if (current == null || current.action == null || current.undoing) {
      return;
    }
    state = AsyncData(
      current.copyWith(undoing: true, undoFailed: false, undoSucceeded: false),
    );
    try {
      final updated = await ref
          .read(activityApiProvider)
          .undoAction(current.action!.id);
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(
          action: updated,
          undoing: false,
          undoFailed: false,
          undoSucceeded: true,
        ),
      );
    } on ApiException {
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(
          undoing: false,
          undoFailed: true,
          undoSucceeded: false,
        ),
      );
    }
  }
}

final actionDetailControllerProvider =
    AsyncNotifierProvider.family<
      ActionDetailController,
      ActionDetailData,
      String
    >(
      ActionDetailController.new,
      retry: (retryCount, error) => null,
    );
