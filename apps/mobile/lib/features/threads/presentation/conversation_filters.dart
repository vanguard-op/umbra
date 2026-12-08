import '../../home/data/home_models.dart';
import '../../home/data/home_selection.dart';

/// Screen 7's filter counts and section rules (FEAT-004, FEAT-007).
///
/// The filter is a view over the loaded rows, not a second request. Waiting is
/// a pending approval or handoff on an active exchange, so a waiting thread
/// also reads as active; closed covers every thread that is not active, which
/// is where a paused, consent-ended, blocked, or safety-closed thread lands.
class ConversationCounts {
  const ConversationCounts({
    required this.active,
    required this.waiting,
    required this.closed,
  });

  final int active;
  final int waiting;
  final int closed;

  int countFor(ConversationsTab tab) {
    return switch (tab) {
      ConversationsTab.active => active,
      ConversationsTab.waiting => waiting,
      ConversationsTab.closed => closed,
    };
  }
}

ConversationCounts conversationCounts(Iterable<ThreadListItem> items) {
  var active = 0;
  var waiting = 0;
  var closed = 0;
  for (final item in items) {
    if (item.waitingForOwner) {
      waiting += 1;
    }
    if (item.thread.status == 'active') {
      active += 1;
    } else {
      closed += 1;
    }
  }
  return ConversationCounts(active: active, waiting: waiting, closed: closed);
}

/// Applies the selected section and the free-text search to the loaded rows.
///
/// Search matches the friend's name and the last message text, mirroring the
/// `q` control C-001 exposes, but runs locally so a filter never costs a
/// request or loses the offline copy. A waiting row still leads the result.
List<ThreadListItem> filterConversationsBySection(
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
  return switch (tab) {
    ConversationsTab.active => item.thread.status == 'active',
    ConversationsTab.waiting => item.waitingForOwner,
    ConversationsTab.closed => item.thread.status != 'active',
  };
}

bool _matchesQuery(ThreadListItem item, String needle) {
  if (needle.isEmpty) {
    return true;
  }
  final name = item.counterpart?.displayName.toLowerCase() ?? '';
  final body = item.lastMessage?.message.body.toLowerCase() ?? '';
  return name.contains(needle) || body.contains(needle);
}
