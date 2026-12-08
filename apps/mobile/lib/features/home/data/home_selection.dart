import 'home_models.dart';

/// Selection rules for Screens 6 and 7 (FEAT-004, FEAT-007).
///
/// The screen documents state requirements, not a layout; these helpers keep
/// the sorting and the seven-day window out of the widgets so both are tested
/// once.

const _recentWindow = Duration(days: 7);

/// Pending approvals that can still be decided, soonest expiry first. Home's
/// decision card opens the first of these (Screen 6).
List<ApprovalListItem> pendingApprovals(
  Iterable<ApprovalListItem> items,
  DateTime now,
) {
  final pending = [
    for (final item in items)
      if (item.approval.status == 'pending' &&
          item.approval.expiresAt.isAfter(now))
        item,
  ];
  pending.sort(
    (first, second) =>
        first.approval.expiresAt.compareTo(second.approval.expiresAt),
  );
  return pending;
}

/// Active threads touched inside the seven-day window, newest first (Screen 6
/// Active threads).
List<ThreadListItem> recentThreads(
  Iterable<ThreadListItem> items,
  DateTime now,
) {
  final cutoff = now.subtract(_recentWindow);
  final recent = [
    for (final item in items)
      if (item.thread.status == 'active' &&
          item.thread.lastMessageAt.isAfter(cutoff))
        item,
  ];
  recent.sort(
    (first, second) =>
        second.thread.lastMessageAt.compareTo(first.thread.lastMessageAt),
  );
  return recent;
}

/// The conversation list order: a thread waiting on the owner first, then the
/// most recently touched (Screen 7 Visual Focus).
List<ThreadListItem> conversationThreads(Iterable<ThreadListItem> items) {
  final ordered = [...items];
  ordered.sort((first, second) {
    if (first.waitingForOwner != second.waitingForOwner) {
      return first.waitingForOwner ? -1 : 1;
    }
    return second.thread.lastMessageAt.compareTo(first.thread.lastMessageAt);
  });
  return ordered;
}

/// The filter tabs Screen 7 declares.
enum ConversationsTab { active, waiting, closed }

/// Applies the selected tab and the free-text search to the loaded rows.
///
/// Search matches the friend's name and the last message text, mirroring the
/// `q` control C-001 exposes, but runs locally so a filter never costs a
/// request or loses the offline copy.
List<ThreadListItem> filterConversations(
  Iterable<ThreadListItem> items, {
  required ConversationsTab tab,
  required String query,
}) {
  final needle = query.trim().toLowerCase();
  final filtered = [
    for (final item in items)
      if (_matchesTab(item, tab) && _matchesQuery(item, needle)) item,
  ];
  return conversationThreads(filtered);
}

bool _matchesTab(ThreadListItem item, ConversationsTab tab) {
  switch (tab) {
    case ConversationsTab.active:
      return item.thread.status == 'active';
    case ConversationsTab.waiting:
      return item.waitingForOwner;
    case ConversationsTab.closed:
      return item.thread.status == 'closed';
  }
}

bool _matchesQuery(ThreadListItem item, String needle) {
  if (needle.isEmpty) {
    return true;
  }
  final name = item.counterpart?.displayName.toLowerCase() ?? '';
  final body = item.lastMessage?.message.body.toLowerCase() ?? '';
  return name.contains(needle) || body.contains(needle);
}
