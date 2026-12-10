import '../../memory/data/memory_models.dart';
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

/// Active threads with other people touched inside the seven-day window,
/// newest first (Screen 6 Active threads).
///
/// The owner-shadow conversation is excluded: the Your shadow card owns that
/// thread, and the section lists threads with other people only.
List<ThreadListItem> recentThreads(
  Iterable<ThreadListItem> items,
  DateTime now,
) {
  final cutoff = now.subtract(_recentWindow);
  final recent = [
    for (final item in items)
      if (item.thread.kind != 'owner_shadow' &&
          item.thread.status == 'active' &&
          item.thread.lastMessageAt.isAfter(cutoff))
        item,
  ];
  recent.sort(
    (first, second) =>
        second.thread.lastMessageAt.compareTo(first.thread.lastMessageAt),
  );
  return recent;
}

/// The owner's sessions with their own shadow, newest first (Screen 7
/// Sessions bottom sheet; FEAT-004).
///
/// The owner may hold many sessions; each is one owner-shadow conversation.
List<ThreadListItem> ownerShadowSessions(Iterable<ThreadListItem> items) {
  final sessions = [
    for (final item in items)
      if (item.thread.kind == 'owner_shadow') item,
  ];
  sessions.sort(
    (first, second) =>
        second.thread.lastMessageAt.compareTo(first.thread.lastMessageAt),
  );
  return sessions;
}

/// The most recent session with the owner's own shadow, when one exists
/// (Screen 6 Your shadow card; Screen 7 pinned row).
ThreadListItem? ownerShadowThread(Iterable<ThreadListItem> items) {
  final sessions = ownerShadowSessions(items);
  return sessions.isEmpty ? null : sessions.first;
}

/// The proposed memory the Your shadow card names (Screen 6 Proposal state,
/// FEAT-002).
///
/// A proposal belongs to the owner-shadow conversation it was extracted from;
/// when that thread has not loaded yet, the newest proposal still stands so the
/// confirmation is never hidden.
ShadowMemory? shadowProposal(
  Iterable<ShadowMemory> memories, {
  ThreadListItem? thread,
}) {
  final threadId = thread?.thread.id;
  final proposed = [
    for (final memory in memories)
      if (memory.status == 'proposed' &&
          (threadId == null || memory.sourceThreadId == threadId))
        memory,
  ];
  if (proposed.isEmpty) {
    return null;
  }
  proposed.sort((first, second) => second.updatedAt.compareTo(first.updatedAt));
  return proposed.first;
}

/// The newest thread proposal still waiting for the owner (Screen 6 Your
/// shadow card Thread proposal, Screen 7 Shadow row Proposal).
HomeThreadProposal? proposedThreadProposal(
  Iterable<HomeThreadProposal> proposals,
) {
  final waiting = [
    for (final proposal in proposals)
      if (proposal.waitsForOwner) proposal,
  ];
  if (waiting.isEmpty) {
    return null;
  }
  waiting.sort((first, second) => second.createdAt.compareTo(first.createdAt));
  return waiting.first;
}

/// Friend threads a confirmed proposal opened (Screen 7 Thread row Spawned).
Set<String> spawnedThreadIds(Iterable<HomeThreadProposal> proposals) => {
  for (final proposal in proposals)
    if (proposal.status == 'confirmed' && proposal.threadId != null)
      proposal.threadId!,
};

/// What the pinned shadow row says waits on the owner (Screen 7 Shadow row
/// states).
enum ShadowRowState { quiet, waiting, proposal }

ShadowRowState shadowRowStateFor({
  required ThreadListItem? ownerThread,
  required Iterable<HomeThreadProposal> proposals,
  required Iterable<ApprovalListItem> approvals,
  required DateTime now,
}) {
  if (proposedThreadProposal(proposals) != null) {
    return ShadowRowState.proposal;
  }
  final spawned = spawnedThreadIds(proposals);
  final approvalWaiting = approvals.any(
    (item) =>
        item.approval.status == 'pending' &&
        item.approval.expiresAt.isAfter(now) &&
        spawned.contains(item.action.threadId),
  );
  if (approvalWaiting || (ownerThread?.waitingForOwner ?? false)) {
    return ShadowRowState.waiting;
  }
  return ShadowRowState.quiet;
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
