import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../home/data/home_models.dart';
import '../data/activity_models.dart';
import '../data/activity_providers.dart';

/// The composed Screen 16 read (FEAT-006, FEAT-008).
///
/// [notFound] is the contract's 404 answer and gets its own state; [failed] is
/// every other read failure. The undo flags track one submission so the screen
/// can show progress, success, and the recovery note after a rejection. The
/// authentication flags track the Stripe handoff: [authenticationOpened] means
/// the browser was opened and the charge is still waiting for Stripe to
/// confirm it.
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
    this.openingAuthentication = false,
    this.authenticationFailed = false,
    this.authenticationOpened = false,
    this.authenticationExpiresAt,
    this.checkingStatus = false,
    this.statusCheckFailed = false,
  });

  final ActivityAction? action;
  final List<ApprovalEntity> approvals;
  final bool failed;
  final bool notFound;
  final bool approvalsFailed;
  final bool undoing;
  final bool undoFailed;
  final bool undoSucceeded;
  final bool openingAuthentication;
  final bool authenticationFailed;
  final bool authenticationOpened;
  final DateTime? authenticationExpiresAt;
  final bool checkingStatus;
  final bool statusCheckFailed;

  ActionDetailData copyWith({
    ActivityAction? action,
    List<ApprovalEntity>? approvals,
    bool? failed,
    bool? notFound,
    bool? approvalsFailed,
    bool? undoing,
    bool? undoFailed,
    bool? undoSucceeded,
    bool? openingAuthentication,
    bool? authenticationFailed,
    bool? authenticationOpened,
    DateTime? authenticationExpiresAt,
    bool clearAuthenticationExpiry = false,
    bool? checkingStatus,
    bool? statusCheckFailed,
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
      openingAuthentication:
          openingAuthentication ?? this.openingAuthentication,
      authenticationFailed: authenticationFailed ?? this.authenticationFailed,
      authenticationOpened: authenticationOpened ?? this.authenticationOpened,
      authenticationExpiresAt: clearAuthenticationExpiry
          ? null
          : (authenticationExpiresAt ?? this.authenticationExpiresAt),
      checkingStatus: checkingStatus ?? this.checkingStatus,
      statusCheckFailed: statusCheckFailed ?? this.statusCheckFailed,
    );
  }
}

class ActionDetailController extends AsyncNotifier<ActionDetailData> {
  ActionDetailController(this.actionId);

  final String actionId;

  @override
  Future<ActionDetailData> build() async {
    final api = ref.read(activityApiProvider);

    ActivityAction action;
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

  /// Opens or resumes the Stripe-hosted authentication step for an
  /// authenticating purchase (Screen 16 Authenticating, FEAT-006).
  ///
  /// The handoff URL stays local to this method and goes straight to the
  /// browser launcher; it is never placed on the action or logged (NFR-040).
  Future<void> openAuthentication() async {
    final current = state.value;
    final record = current?.action;
    if (current == null ||
        record == null ||
        record.action.status != 'authenticating' ||
        current.openingAuthentication) {
      return;
    }
    state = AsyncData(
      current.copyWith(
        openingAuthentication: true,
        authenticationFailed: false,
      ),
    );
    try {
      final handoff = await ref
          .read(activityApiProvider)
          .createAuthentication(actionId);
      final opened = await ref
          .read(activityBrowserLauncherProvider)
          .open(handoff.authenticationUrl);
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(
          openingAuthentication: false,
          authenticationFailed: !opened,
          authenticationOpened: opened,
          authenticationExpiresAt: opened ? handoff.expiresAt : null,
          clearAuthenticationExpiry: !opened,
        ),
      );
    } on ApiException {
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(
          openingAuthentication: false,
          authenticationFailed: true,
          authenticationOpened: false,
          clearAuthenticationExpiry: true,
        ),
      );
    }
  }

  /// Re-reads the action after the owner returns from the Stripe step or asks
  /// to check it. A confirmed challenge has moved to executed; a failed one to
  /// failed. The current result stays on screen if the read fails.
  Future<void> checkStatus() async {
    final current = state.value;
    if (current == null || current.action == null || current.checkingStatus) {
      return;
    }
    state = AsyncData(
      current.copyWith(checkingStatus: true, statusCheckFailed: false),
    );
    try {
      final updated = await ref.read(activityApiProvider).getAction(actionId);
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(
          action: updated,
          checkingStatus: false,
          statusCheckFailed: false,
          authenticationOpened: updated.action.status == 'authenticating'
              ? current.authenticationOpened
              : false,
          clearAuthenticationExpiry: updated.action.status != 'authenticating',
        ),
      );
    } on ApiException {
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(checkingStatus: false, statusCheckFailed: true),
      );
    }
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
          .undoAction(current.action!.action.id);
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
    >(ActionDetailController.new, retry: (retryCount, error) => null);
