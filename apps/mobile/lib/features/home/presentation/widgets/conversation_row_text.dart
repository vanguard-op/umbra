import '../../../../l10n/app_localizations.dart';
import '../../data/home_models.dart';

/// The name, next action, and preview a Screen 7 row reads (FEAT-004,
/// FEAT-007).
///
/// An owner-shadow thread has no counterpart in the list page, so the row
/// names the shadow from the agent label it signs its messages with rather
/// than falling back to "A friend". Only the C-003 agent label carries a name;
/// a system notice or another non-agent label is not a name.
String conversationRowName(AppLocalizations l10n, ThreadListItem item) {
  final counterpart = item.counterpart?.displayName.trim() ?? '';
  if (counterpart.isNotEmpty) {
    return counterpart;
  }
  if (item.thread.kind == 'owner_shadow') {
    return _shadowName(item) ?? l10n.threadYourShadow;
  }
  return l10n.threadFallbackName;
}

/// A session row's title: the first owner message the server truncated
/// (C-001 revision 23), or New chat while the session holds none (Screen 7
/// Session row New).
String sessionTitle(AppLocalizations l10n, ThreadListItem item) {
  final title = item.title?.trim() ?? '';
  return title.isEmpty ? l10n.conversationsSessionUntitled : title;
}

/// The decision a waiting row leads with (C-001 revision 13, Screen 7).
///
/// The contract keeps [ThreadListItem.pendingDecision] null unless the thread
/// waits, so a lapsed or quiet row falls back to the latest message. A waiting
/// row that arrived without a decision (an older server, a malformed list
/// page) still renders its waiting state; it simply has nothing further to
/// name.
PendingDecision? conversationRowDecision(ThreadListItem item) {
  return item.waitingForOwner ? item.pendingDecision : null;
}

/// The row's primary line: a waiting row carries its next action instead of
/// claiming there is no message.
String conversationRowPreview(AppLocalizations l10n, ThreadListItem item) {
  final body = item.lastMessage?.message.body.trim() ?? '';
  if (body.isNotEmpty) {
    return body;
  }
  return item.waitingForOwner
      ? l10n.threadWaitingNoMessage
      : l10n.threadNoMessage;
}

/// The pause causes a Screen 7 row names above the latest message
/// (C-001 revision 14, FEAT-004). An owner cause names the owner who set it,
/// or the signed-in owner; safety and provider causes say what is holding the
/// thread. A paused row with no cause list still reads as a safety review,
/// matching the contract's rule for threads recorded before the property.
List<String> conversationRowPauseLabels(
  AppLocalizations l10n,
  ThreadListItem item,
  String currentUserId,
) {
  if (item.thread.status != 'paused') {
    return const [];
  }
  final causes = item.thread.effectivePauseCauses;
  final name = item.counterpart?.displayName.trim() ?? '';
  return [
    if (causes.contains('owner'))
      item.thread.pausedByUserId == currentUserId
          ? l10n.conversationsPausedByYou
          : l10n.conversationsPausedByOwner(
              name.isEmpty ? l10n.threadFallbackOwner : name,
            ),
    if (causes.contains('safety')) l10n.conversationsPausedSafety,
    if (causes.contains('provider')) l10n.conversationsPausedProvider,
  ];
}

/// "Waiting on you", "Paused", "Closed", or "In progress" for the row.
String conversationRowNextAction(AppLocalizations l10n, ThreadListItem item) {
  if (item.waitingForOwner) {
    return l10n.threadStatusWaiting;
  }
  return switch (item.thread.status) {
    'paused' => l10n.threadStatusPaused,
    'closed' => l10n.threadStatusClosed,
    _ => l10n.threadStatusActive,
  };
}

/// The agent label is "\{shadow\} · agent for \{owner\}" (C-003), so the part
/// before the separator is the shadow's own name.
String? _shadowName(ThreadListItem item) {
  final label = item.lastMessage?.message.disclosureLabel.trim() ?? '';
  // C-003 renders an agent label as "{shadow} · agent for {owner}". A message
  // without that separator is a system or safety notice, not the shadow, so it
  // must not become the row's name.
  if (!label.contains('·')) {
    return null;
  }
  final name = label.split('·').first.trim();
  return name.isEmpty ? null : name;
}
