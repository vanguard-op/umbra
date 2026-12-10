import 'package:intl/intl.dart';

import '../../../core/api/api_failure.dart';
import '../../../l10n/app_localizations.dart';
import '../data/thread_models.dart';
import '../data/thread_selection.dart';

/// The thread's own copy and formatting rules (Screen 8; FEAT-004, FEAT-009,
/// FEAT-010, FEAT-011). Keeping them here lets the header, list, notices, and
/// approval sheet agree on one name and one relative time.
String threadTitle(
  ThreadData data,
  String currentUserId,
  AppLocalizations l10n,
) {
  if (data.thread.kind == 'owner_shadow') {
    final shadow = _ownerShadow(data, currentUserId);
    final name = shadow?.name.trim() ?? '';
    return name.isEmpty ? l10n.threadYourShadow : name;
  }
  return threadFriendName(data, currentUserId, l10n);
}

String threadFriendName(
  ThreadData data,
  String currentUserId,
  AppLocalizations l10n,
) {
  for (final user in data.detail.users) {
    if (user.id != currentUserId) {
      return user.displayName;
    }
  }
  return l10n.threadFallbackFriend;
}

String threadOwnerName(
  ThreadData data,
  String currentUserId,
  AppLocalizations l10n,
) {
  for (final user in data.detail.users) {
    if (user.id == currentUserId) {
      return user.displayName;
    }
  }
  return l10n.threadFallbackOwner;
}

/// The shadow that speaks for the other person, for the shadow profile
/// (Screen 8 Shadow profile; FEAT-009).
ThreadShadow? threadCounterpartShadow(ThreadData data, String currentUserId) {
  final counterpart = counterpartFor(data.detail, currentUserId);
  if (counterpart == null) {
    return null;
  }
  for (final shadow in data.detail.shadows) {
    if (shadow.userId == counterpart.id) {
      return shadow;
    }
  }
  return null;
}

/// The owner's own shadow, for the owner-shadow profile (Screen 8 Shadow
/// profile Owner shadow; FEAT-009).
ThreadShadow? threadOwnerShadow(ThreadData data, String currentUserId) =>
    _ownerShadow(data, currentUserId);

({String title, String body}) threadDisclosure(
  ThreadData data,
  String currentUserId,
  AppLocalizations l10n,
) {
  if (data.thread.kind == 'owner_shadow') {
    final shadow = _ownerShadow(data, currentUserId);
    final name = shadow?.name.trim() ?? '';
    return (
      title: l10n.threadDisclosureOwnerTitle,
      body: l10n.threadDisclosureOwnerBody(
        name.isEmpty ? l10n.threadYourShadow : name,
      ),
    );
  }
  return (
    title: l10n.threadDisclosureShadowTitle,
    body: l10n.threadDisclosureShadowBody(
      threadOwnerName(data, currentUserId, l10n),
      threadFriendName(data, currentUserId, l10n),
    ),
  );
}

/// The pause notice title for an owner cause: it names the owner who set it,
/// or the signed-in owner when they did (Screen 8 Thread pause notice).
String threadPausedByTitle(
  ThreadData data,
  String currentUserId,
  AppLocalizations l10n,
) {
  final pausedBy = data.thread.pausedByUserId;
  if (pausedBy == currentUserId) {
    return l10n.threadPausedByYouTitle;
  }
  if (pausedBy == null) {
    // The contract always names the pauser; if it does not, the other
    // participant is the only owner who could have set it.
    return l10n.threadPausedByOwnerTitle(
      threadFriendName(data, currentUserId, l10n),
    );
  }
  for (final user in data.detail.users) {
    if (user.id == pausedBy) {
      return l10n.threadPausedByOwnerTitle(user.displayName);
    }
  }
  return l10n.threadPausedByOwnerTitle(l10n.threadFallbackOwner);
}

/// When the current owner pause began, relative to the screen's clock
/// (Screen 8 Thread pause notice).
String? threadPausedAtLabel(
  ThreadData data,
  DateTime now,
  AppLocalizations l10n,
) {
  final pausedAt = data.thread.pausedAt;
  if (pausedAt == null) {
    return null;
  }
  return l10n.threadPausedWhen(relativePast(l10n, pausedAt, now));
}

/// The label beside a sender group (Screen 8 Message header).
///
/// An agent message is named by the shadow that sent it, resolved from
/// `senderShadowId`; only a human message from the reader reads You. The
/// header carries the agent icon, the shadow's name, and the time, and never
/// the You label (FEAT-009, Screens 8 and 28).
String threadSenderLabel(
  ThreadMessageItem item,
  ThreadData data,
  String currentUserId,
  AppLocalizations l10n,
) {
  final message = item.message;
  if (message.senderType == 'system') {
    return l10n.threadSystemSender;
  }
  if (message.senderType == 'shadow') {
    final shadow = threadShadowFor(message.senderShadowId, data);
    final name = shadow?.name.trim() ?? '';
    return name.isEmpty ? l10n.threadAgentBadge : name;
  }
  if (isOwnMessage(message, currentUserId, data.detail.shadows)) {
    return l10n.threadYouSender;
  }
  final user = threadUserFor(message.senderUserId, data);
  return user?.displayName ?? l10n.threadFallbackOwner;
}

/// The person a shadow speaks for, shown beside its message in a friend
/// thread (Screen 28 Message header; FEAT-009).
///
/// A session carries only the owner's own shadow, so its header does not
/// repeat the owner. In a friend thread two agents speak and the owner line
/// tells them apart by name rather than by side.
String? threadShadowOwner(
  ThreadMessageItem item,
  ThreadData data,
  AppLocalizations l10n,
) {
  if (item.message.senderType != 'shadow' || data.isOwnerShadow) {
    return null;
  }
  final shadow = threadShadowFor(item.message.senderShadowId, data);
  final owner = threadUserFor(shadow?.userId, data);
  final name = owner?.displayName.trim() ?? '';
  if (name.isEmpty) {
    return null;
  }
  return l10n.threadForOwner(name);
}

/// The shadow a message names by `senderShadowId`, or null when the thread
/// read carries no such shadow (Screen 28 Message header; FEAT-009).
ThreadShadow? threadShadowFor(String? shadowId, ThreadData data) {
  if (shadowId == null) {
    return null;
  }
  for (final shadow in data.detail.shadows) {
    if (shadow.id == shadowId) {
      return shadow;
    }
  }
  return null;
}

/// The owner a shadow acts for, as the thread read names it (FEAT-009).
ThreadUserSummary? threadUserFor(String? userId, ThreadData data) {
  if (userId == null) {
    return null;
  }
  for (final user in data.detail.users) {
    if (user.id == userId) {
      return user;
    }
  }
  return null;
}

/// The clock time beside a sender group, in the owner's locale. A thread
/// reads as a chat, so each group carries the time it was sent rather than a
/// relative age.
String formatMessageTime(AppLocalizations l10n, DateTime time) {
  return DateFormat.jm(l10n.localeName).format(time.toLocal());
}

/// The day separator label between message days (Screen 8 Message list).
String formatMessageDay(AppLocalizations l10n, DateTime time) {
  return DateFormat.MMMEd(l10n.localeName).format(time.toLocal());
}

/// A stable local calendar-day key so two messages on the same day share a
/// separator without comparing instants.
String messageDayKey(DateTime time) {
  final local = time.toLocal();
  return '${local.year}-${local.month}-${local.day}';
}

String relativePast(AppLocalizations l10n, DateTime time, DateTime now) {
  final delta = now.difference(time);
  if (delta.inMinutes < 1) {
    return l10n.timeJustNow;
  }
  if (delta.inHours < 1) {
    return l10n.timeMinutesAgo(delta.inMinutes);
  }
  if (delta.inDays < 1) {
    return l10n.timeHoursAgo(delta.inHours);
  }
  return l10n.timeDaysAgo(delta.inDays);
}

String relativeFuture(AppLocalizations l10n, DateTime time, DateTime now) {
  final delta = time.difference(now);
  if (delta.inMinutes <= 1) {
    return l10n.timeInMinutes(1);
  }
  if (delta.inHours < 1) {
    return l10n.timeInMinutes(delta.inMinutes);
  }
  if (delta.inDays < 1) {
    return l10n.timeInHours(delta.inHours);
  }
  return l10n.timeInDays(delta.inDays);
}

String holdCategoryLabel(AppLocalizations l10n, String category) {
  return switch (category) {
    'self_harm' => l10n.threadHoldSelfHarm,
    'violence' => l10n.threadHoldViolence,
    'sexual' => l10n.threadHoldSexual,
    'coercion' => l10n.threadHoldCoercion,
    'unclassified' => l10n.threadHoldUnclassified,
    _ => l10n.threadGenericCategory,
  };
}

String holdStatusLabel(AppLocalizations l10n, String status) {
  return switch (status) {
    'blocked' => l10n.threadBlocked,
    'cleared' => l10n.threadCleared,
    _ => l10n.threadHeld,
  };
}

String messageStatusLabel(AppLocalizations l10n, String status) {
  return switch (status) {
    'held' => l10n.threadHeld,
    'blocked' => l10n.threadBlocked,
    'delivered' || 'sent' => l10n.threadStatusActive,
    _ => l10n.threadSending,
  };
}

/// The Reporter-facing title for a case state (Screen 8 Report status notice).
String reportStatusTitle(AppLocalizations l10n, String status) {
  return switch (status) {
    'triaged' => l10n.threadReportStatusTriagedTitle,
    'resolved' => l10n.threadReportStatusResolvedTitle,
    'dismissed' => l10n.threadReportStatusDismissedTitle,
    _ => l10n.threadReportStatusOpenTitle,
  };
}

/// The Reporter-facing outcome for a case state (Screen 8 Report status
/// notice; the same sentences the Settings reports section uses).
String reportStatusOutcome(AppLocalizations l10n, String status) {
  return switch (status) {
    'triaged' => l10n.threadReportStatusTriagedBody,
    'resolved' => l10n.threadReportStatusResolvedBody,
    'dismissed' => l10n.threadReportStatusDismissedBody,
    _ => l10n.threadReportStatusOpenBody,
  };
}

/// A closed case carries its resolution date; open and triaged do not.
bool reportStatusClosed(String status) =>
    status == 'resolved' || status == 'dismissed';

/// The report category label shared by the dialog, notice, and Settings row.
String reportCategoryLabel(AppLocalizations l10n, String category) {
  return switch (category) {
    'harassment' => l10n.threadReportHarassment,
    'impersonation' => l10n.threadReportImpersonation,
    'sexual' => l10n.threadReportSexual,
    'self_harm' => l10n.threadReportSelfHarm,
    'spam' => l10n.threadReportSpam,
    'privacy' => l10n.threadReportPrivacy,
    _ => l10n.threadReportSafety,
  };
}

/// One filed or resolved time for a report row, in the owner's locale.
String formatReportTimestamp(AppLocalizations l10n, DateTime time) {
  return DateFormat.yMMMd(l10n.localeName).add_jm().format(time.toLocal());
}

String actionCategoryLabel(AppLocalizations l10n, String category) {
  return switch (category) {
    'scheduling' => l10n.threadActionScheduling,
    'purchase' => l10n.threadActionPurchase,
    'data_share' => l10n.threadActionDataShare,
    _ => l10n.threadActionMessaging,
  };
}

String approvalRiskLabel(AppLocalizations l10n, String riskLevel) {
  return switch (riskLevel) {
    'low' => l10n.threadApprovalRiskLow,
    'high' => l10n.threadApprovalRiskHigh,
    _ => l10n.threadApprovalRiskMedium,
  };
}

String costLabel(AppLocalizations l10n, int cents) {
  if (cents <= 0) {
    return l10n.threadApprovalNoCost;
  }
  return NumberFormat.currency(
    locale: l10n.localeName,
    decimalDigits: 2,
  ).format(cents / 100);
}

/// A write failure the screen owns, as the owner-facing sentence the area
/// catalog declares. A server detail string never reaches the UI.
String failureMessage(AppLocalizations l10n, ApiFailure failure) {
  return switch (failure) {
    UnauthorizedFailure() => l10n.threadActionSignedOut,
    ForbiddenFailure() => l10n.threadActionForbidden,
    ConflictFailure() => l10n.threadActionConflict,
    NotFoundFailure() => l10n.threadActionNotFound,
    NetworkFailure() => l10n.threadActionOffline,
    ValidationFailure() => l10n.threadActionValidation,
    RateLimitedFailure() => l10n.threadActionRateLimited,
    _ => l10n.threadActionGeneric,
  };
}

ThreadShadow? _ownerShadow(ThreadData data, String currentUserId) {
  for (final shadow in data.detail.shadows) {
    if (shadow.userId == currentUserId) {
      return shadow;
    }
  }
  return null;
}
