import 'home_models.dart';
import 'home_selection.dart';

/// The short digest summary Screen 6 shows beneath the decision card
/// (Screen 6 Digest card, FEAT-012).
///
/// The contract exposes no digest entity, so the summary is computed from the
/// reads Home already performs: the day's executed actions, the conversations
/// closed today, and the approvals still waiting. Nothing here invents a value
/// the API does not return.
class HomeDigestSummary {
  const HomeDigestSummary({
    required this.executedActions,
    required this.resolvedThreads,
    required this.pendingApprovals,
  });

  final int executedActions;
  final int resolvedThreads;
  final int pendingApprovals;

  bool get hasActivity =>
      executedActions > 0 || resolvedThreads > 0 || pendingApprovals > 0;
}

/// Computes the digest counts in the calendar of [now].
///
/// A test passes a UTC clock and gets UTC day boundaries; the app passes its
/// local clock, so "today" follows the device zone the owner sees.
HomeDigestSummary buildHomeDigestSummary({
  required Iterable<ActionEntity> actions,
  required Iterable<ThreadListItem> threads,
  required Iterable<ApprovalListItem> approvals,
  required DateTime now,
}) {
  final start = _startOfDay(now);
  final end = _startOfNextDay(now);

  final executed = actions.where((action) {
    if (action.status != 'executed') {
      return false;
    }
    final at = action.executedAt ?? action.createdAt;
    return !at.isBefore(start) && at.isBefore(end);
  }).length;

  final resolved = threads.where((item) {
    if (item.thread.status != 'closed') {
      return false;
    }
    final at = item.thread.lastMessageAt;
    return !at.isBefore(start) && at.isBefore(end);
  }).length;

  return HomeDigestSummary(
    executedActions: executed,
    resolvedThreads: resolved,
    pendingApprovals: pendingApprovals(approvals, now).length,
  );
}

DateTime _startOfDay(DateTime now) => now.isUtc
    ? DateTime.utc(now.year, now.month, now.day)
    : DateTime(now.year, now.month, now.day);

DateTime _startOfNextDay(DateTime now) {
  final start = _startOfDay(now);
  return now.isUtc
      ? DateTime.utc(start.year, start.month, start.day + 1)
      : DateTime(start.year, start.month, start.day + 1);
}

/// The lower bound Home requests for the action page.
///
/// One day before the local day starts so a late proposal executed after
/// midnight is still in the page; the summary then keeps only today's
/// completions.
DateTime homeDigestActionWindowStart(DateTime now) =>
    _startOfDay(now).subtract(const Duration(days: 1));
