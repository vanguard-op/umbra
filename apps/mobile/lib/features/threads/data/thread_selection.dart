import '../../memory/data/memory_models.dart';
import 'thread_models.dart';

/// Selection rules for Screen 8 (FEAT-004, FEAT-009, FEAT-011).
///
/// The screen document states requirements, not a layout; these helpers keep
/// ordering, ownership, and hold choices out of the widgets so they are tested
/// once and every surface agrees.
enum ThreadComposerState { editable, readOnly }

/// The variant the shadow profile renders (Screen 8 Shadow profile states;
/// FEAT-009). Blocked, unavailable, consent none, ended, and the failed
/// contact read each own a different action set.
enum ShadowProfileState {
  friend,
  ownerShadow,
  blocked,
  consentNone,
  ended,
  unavailable,
  error,
}

ShadowProfileState shadowProfileStateFor(ThreadData data) {
  if (data.isOwnerShadow) {
    return ShadowProfileState.ownerShadow;
  }
  if (data.contactStateFailed) {
    return ShadowProfileState.error;
  }
  if (data.block != null) {
    return ShadowProfileState.blocked;
  }
  if (data.contactUnavailable) {
    return ShadowProfileState.unavailable;
  }
  if (data.consentEnded) {
    return ShadowProfileState.consentNone;
  }
  // A revoked friendship leaves no row for the counterpart, and the server
  // closes every thread it carried (schema.md Friendship revocation).
  if (data.thread.status == 'closed' && data.friendship == null) {
    return ShadowProfileState.ended;
  }
  return ShadowProfileState.friend;
}

/// What the thread menu offers for delivery state (Screen 8 Thread menu,
/// C-001 revision 14, FEAT-004).
enum ThreadPauseAction { none, pause, resume }

/// Oldest first, so the latest message and the control that follows it sit at
/// the end of the list (Screen 8 Visual Focus).
List<ThreadMessageItem> chronologicalThreadMessages(
  Iterable<ThreadMessageItem> messages,
) {
  final ordered = [...messages];
  ordered.sort((first, second) {
    final byTime = first.message.createdAt.compareTo(second.message.createdAt);
    return byTime != 0 ? byTime : first.message.id.compareTo(second.message.id);
  });
  return ordered;
}

/// Whether the signed-in owner wrote the message, directly or through the
/// shadow they own (FEAT-009, FEAT-011 visibility rule).
bool isOwnMessage(
  ThreadMessageEntity message,
  String currentUserId,
  Iterable<ThreadShadow> shadows,
) {
  if (message.senderUserId == currentUserId) {
    return true;
  }
  final shadowId = message.senderShadowId;
  if (shadowId == null) {
    return false;
  }
  return shadows.any(
    (shadow) => shadow.id == shadowId && shadow.userId == currentUserId,
  );
}

/// Whether a message was withheld and is visible only to its sender
/// (FEAT-011).
bool isHeldOrBlocked(ThreadMessageEntity message) =>
    message.status == 'held' || message.status == 'blocked';

/// The message the first view focuses: the newest shadow message that the
/// reader can see (Screen 8 Visual Focus).
ThreadMessageEntity? latestVisibleShadowMessage(
  Iterable<ThreadMessageItem> messages, {
  required String currentUserId,
  required Iterable<ThreadShadow> shadows,
}) {
  final ordered = chronologicalThreadMessages(messages);
  for (var index = ordered.length - 1; index >= 0; index--) {
    final item = ordered[index];
    if (item.message.senderType != 'shadow') {
      continue;
    }
    if (isHeldOrBlocked(item.message) &&
        !isOwnMessage(item.message, currentUserId, shadows)) {
      continue;
    }
    return item.message;
  }
  return null;
}

/// The self-harm hold that turns on crisis resources, ignoring a cleared hold
/// (FEAT-011, Screen 8 Crisis resources).
ThreadMessageHold? selfHarmHold(Iterable<ThreadMessageItem> messages) {
  for (final item in messages) {
    final hold = item.hold;
    if (hold != null &&
        hold.category == 'self_harm' &&
        hold.status != 'cleared') {
      return hold;
    }
  }
  return null;
}

/// The pending approval attached to this thread, oldest first so the sheet
/// shows the one that expires soonest (Screen 8 Approval bottom sheet).
ThreadApprovalListItem? approvalForThread(
  Iterable<ThreadApprovalListItem> items,
  String threadId,
) {
  final matched = [
    for (final item in items)
      if (item.action.threadId == threadId && item.approval.status == 'pending')
        item,
  ];
  if (matched.isEmpty) {
    return null;
  }
  matched.sort(
    (first, second) =>
        first.approval.expiresAt.compareTo(second.approval.expiresAt),
  );
  return matched.first;
}

/// A request past its stated expiry is expired and cannot be decided
/// (Screen 8 Approval Expanded state).
bool isApprovalExpired(ThreadApproval approval, DateTime now) =>
    approval.status != 'pending' || !approval.expiresAt.isAfter(now);

/// The friendship behind the other participant of a thread, when there is one
/// (Screen 8 Withdraw consent dialog, Ended). A revoked friendship is returned
/// so the screen can render the ended notice; the list arrives newest first, so
/// a later accepted friendship wins over an older revoked one.
ThreadFriendship? friendshipForCounterpart(
  ThreadDetailEntity detail,
  String currentUserId,
  Iterable<ThreadFriendshipItem> friendships,
) {
  final counterparts = [
    for (final user in detail.users)
      if (user.id != currentUserId) user,
  ];
  if (counterparts.isEmpty) {
    return null;
  }
  final counterpart = counterparts.first;
  for (final item in friendships) {
    if (item.counterpart.id != counterpart.id) {
      continue;
    }
    switch (item.friendship.status) {
      case 'accepted':
      case 'blocked':
      case 'revoked':
        return item.friendship;
    }
  }
  return null;
}

/// The analytics report class a hold maps to (`docs/Umbra/analytics.md`
/// EVT-024). The event schema carries a Report category, so violence and
/// coercion report as harassment; an unclassified hold has no risk class and
/// emits no event.
String? reportCategoryForHold(String category) {
  switch (category) {
    case 'self_harm':
      return 'self_harm';
    case 'sexual':
      return 'sexual';
    case 'violence':
    case 'coercion':
      return 'harassment';
    default:
      return null;
  }
}

/// The viewer's own block of the other participant, when one exists
/// (FEAT-010). A block covers the person and their shadow.
ThreadBlockEntity? blockForCounterpart(
  ThreadDetailEntity detail,
  String currentUserId,
  Iterable<ThreadBlockEntity> blocks,
) {
  final counterpart = counterpartFor(detail, currentUserId);
  if (counterpart == null) {
    return null;
  }
  for (final block in blocks) {
    if (block.blockedUserId == counterpart.id) {
      return block;
    }
  }
  return null;
}

/// The other participant of a two-person thread (Screen 8).
ThreadUserSummary? counterpartFor(
  ThreadDetailEntity detail,
  String currentUserId,
) {
  for (final user in detail.users) {
    if (user.id != currentUserId) {
      return user;
    }
  }
  return null;
}

/// True when a blocked friendship carries no block the viewer placed, so the
/// other person blocked the viewer (Screen 8 Unavailable; FEAT-010).
bool contactUnavailableFor({
  required ThreadUserSummary? counterpart,
  required ThreadBlockEntity? block,
  required ThreadFriendship? friendship,
}) {
  return counterpart != null &&
      block == null &&
      friendship?.status == 'blocked';
}

/// The memory the shadow proposes to keep from this conversation, newest
/// first (Screen 8 Memory proposal, FEAT-002).
///
/// A proposal belongs to the thread it was extracted from: the card must never
/// show a memory captured in another conversation.
ShadowMemory? proposedMemoryForThread(
  Iterable<ShadowMemory> memories,
  String threadId,
) {
  final proposed = [
    for (final memory in memories)
      if (memory.status == 'proposed' && memory.sourceThreadId == threadId)
        memory,
  ];
  if (proposed.isEmpty) {
    return null;
  }
  proposed.sort((first, second) => second.updatedAt.compareTo(first.updatedAt));
  return proposed.first;
}

/// The time of the owner message a memory came from, when that message is in
/// the loaded history (Screen 8 Memory proposal source time).
DateTime? memorySourceTime(
  ShadowMemory memory,
  Iterable<ThreadMessageItem> messages,
) {
  final messageId = memory.sourceMessageId;
  if (messageId == null || messageId.isEmpty) {
    return null;
  }
  for (final item in messages) {
    if (item.message.id == messageId) {
      return item.message.createdAt;
    }
  }
  return null;
}

ThreadComposerState composerStateFor(ThreadData data) {
  if (data.readOnly) {
    return ThreadComposerState.readOnly;
  }
  // A pause holds shadow replies, never the owners' own messages: both owners
  // can still write while the thread is paused (FEAT-004, Screen 8 Paused by
  // owner).
  return ThreadComposerState.editable;
}

/// Whether the viewer may pause or resume this thread.
///
/// Pause needs a participant on an active shadow-to-shadow thread. Resume goes
/// only to the owner who set the owner pause, and never while a safety or
/// provider cause also holds the thread: those clear on the server's terms
/// (Screen 8 Paused by owner, Paused for safety review, Paused by owner and
/// safety review).
ThreadPauseAction threadPauseActionFor(ThreadData data, String currentUserId) {
  if (data.thread.kind == 'owner_shadow' || data.readOnly) {
    return ThreadPauseAction.none;
  }
  final participant = data.detail.participants.any(
    (row) => row.userId == currentUserId,
  );
  if (!participant) {
    return ThreadPauseAction.none;
  }
  if (data.thread.status == 'active') {
    return ThreadPauseAction.pause;
  }
  final causes = data.thread.effectivePauseCauses;
  final ownerPauseOnly = causes.length == 1 && causes.contains('owner');
  if (ownerPauseOnly && data.thread.pausedByUserId == currentUserId) {
    return ThreadPauseAction.resume;
  }
  return ThreadPauseAction.none;
}
