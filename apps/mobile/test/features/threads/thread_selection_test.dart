import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/features/threads/data/thread_models.dart';
import 'package:umbra/features/threads/data/thread_selection.dart';

import 'support/thread_fakes.dart';

void main() {
  test('orders messages oldest first', () {
    final older = threadItem(
      message: threadMessage(
        id: 'older',
        createdAt: DateTime.utc(2026, 12, 5, 9),
      ),
    );
    final newer = threadItem(
      message: threadMessage(
        id: 'newer',
        createdAt: DateTime.utc(2026, 12, 5, 11),
      ),
    );

    final ordered = chronologicalThreadMessages([newer, older]);

    expect(ordered.map((item) => item.message.id), ['older', 'newer']);
  });

  test('an owner owns both their own messages and their shadow messages', () {
    final shadows = threadDetail().shadows;
    expect(
      isOwnMessage(
        threadMessage(
          senderType: 'human',
          senderUserId: 'user-1',
          senderShadowId: null,
        ),
        'user-1',
        shadows,
      ),
      isTrue,
    );
    expect(
      isOwnMessage(
        threadMessage(senderShadowId: 'shadow-1'),
        'user-1',
        shadows,
      ),
      isTrue,
    );
    expect(
      isOwnMessage(
        threadMessage(senderShadowId: 'shadow-2'),
        'user-1',
        shadows,
      ),
      isFalse,
    );
  });

  test('the latest visible shadow message skips another party\'s held '
      'message', () {
    final visible = threadItem(
      message: threadMessage(
        id: 'visible',
        createdAt: DateTime.utc(2026, 12, 5, 10),
      ),
    );
    final hidden = threadItem(
      message: threadMessage(
        id: 'hidden',
        senderShadowId: 'shadow-2',
        status: 'held',
        createdAt: DateTime.utc(2026, 12, 5, 11),
      ),
      hold: threadHold(messageId: 'hidden'),
    );

    final latest = latestVisibleShadowMessage(
      [visible, hidden],
      currentUserId: 'user-1',
      shadows: threadDetail().shadows,
    );

    expect(latest?.id, 'visible');
  });

  test('a self-harm hold turns on crisis resources until it is cleared', () {
    final open = threadItem(hold: threadHold());
    final cleared = threadItem(
      hold: threadHold(id: 'hold-2', status: 'cleared'),
    );

    expect(selfHarmHold([open])?.category, 'self_harm');
    expect(selfHarmHold([cleared]), isNull);
  });

  test('picks the pending approval attached to the thread that expires '
      'soonest', () {
    final later = threadApproval(
      id: 'later',
      expiresAt: DateTime.utc(2026, 12, 6, 18),
    );
    final sooner = threadApproval(
      id: 'sooner',
      expiresAt: DateTime.utc(2026, 12, 5, 18),
    );
    final otherThread = threadApproval(
      id: 'other',
      threadId: 'thread-2',
      expiresAt: DateTime.utc(2026, 12, 5, 13),
    );

    final selected = approvalForThread([
      later,
      otherThread,
      sooner,
    ], 'thread-1');

    expect(selected?.approval.id, 'sooner');
  });

  test('an approval is expired at its stated time and after a decision', () {
    final approval = threadApproval();
    expect(isApprovalExpired(approval.approval, threadTestNow), isFalse);
    expect(
      isApprovalExpired(
        approval.approval,
        threadTestNow.add(const Duration(hours: 7)),
      ),
      isTrue,
    );
    expect(
      isApprovalExpired(
        approval.approval.copyWith(status: 'denied'),
        threadTestNow,
      ),
      isTrue,
    );
  });

  test('finds the friendship behind the other participant', () {
    final detail = threadDetail();
    final friendship = friendshipForCounterpart(
      detail,
      'user-1',
      threadFriendshipPage().items,
    );

    expect(friendship?.id, 'friendship-1');
    expect(
      friendshipForCounterpart(
        threadDetail(kind: 'owner_shadow'),
        'user-1',
        threadFriendshipPage().items,
      ),
      isNull,
    );
  });

  test('finds a revoked friendship so the thread can show it ended', () {
    final friendship = friendshipForCounterpart(
      threadDetail(),
      'user-1',
      threadFriendshipPage(status: 'revoked').items,
    );

    expect(friendship?.status, 'revoked');
  });

  test('a newer accepted friendship wins over an older revoked row', () {
    final revoked = ThreadFriendshipItem(
      friendship: threadFriendship(id: 'old', status: 'revoked'),
      counterpart: threadUser(id: 'user-2', displayName: 'Ravi Menon'),
    );
    final accepted = ThreadFriendshipItem(
      friendship: threadFriendship(id: 'new', status: 'accepted'),
      counterpart: threadUser(id: 'user-2', displayName: 'Ravi Menon'),
    );

    final friendship = friendshipForCounterpart(threadDetail(), 'user-1', [
      accepted,
      revoked,
    ]);

    expect(friendship?.id, 'new');
  });

  test('the composer stays writable while paused and closes on read-only', () {
    final active = ThreadData(
      detail: threadDetail(),
      messages: const [],
      approval: null,
      decision: null,
      friendship: null,
      offline: false,
      consentEnded: false,
      takenOver: false,
    );
    expect(composerStateFor(active), ThreadComposerState.editable);

    // A pause holds shadow replies, not the owners' own messages (FEAT-004).
    expect(
      composerStateFor(active.copyWith(detail: threadDetail(status: 'paused'))),
      ThreadComposerState.editable,
    );
    expect(
      composerStateFor(active.copyWith(consentEnded: true)),
      ThreadComposerState.readOnly,
    );
    expect(
      composerStateFor(active.copyWith(friendshipEnded: true)),
      ThreadComposerState.readOnly,
    );
    expect(
      composerStateFor(active.copyWith(detail: threadDetail(status: 'closed'))),
      ThreadComposerState.readOnly,
    );
  });
  test('the pause action follows the causes and who set the pause', () {
    ThreadData data({
      ThreadEntity? thread,
      bool consentEnded = false,
      ThreadBlockEntity? block,
    }) => ThreadData(
      detail: threadDetail(thread: thread),
      messages: const [],
      approval: null,
      decision: null,
      friendship: null,
      offline: false,
      consentEnded: consentEnded,
      takenOver: false,
      block: block,
    );

    expect(
      threadPauseActionFor(data(thread: threadEntity()), 'user-1'),
      ThreadPauseAction.pause,
    );
    expect(
      threadPauseActionFor(
        data(thread: threadEntity(kind: 'owner_shadow')),
        'user-1',
      ),
      ThreadPauseAction.none,
    );
    expect(
      threadPauseActionFor(
        data(thread: threadEntity(status: 'closed')),
        'user-1',
      ),
      ThreadPauseAction.none,
    );
    expect(
      threadPauseActionFor(data(consentEnded: true), 'user-1'),
      ThreadPauseAction.none,
    );
    expect(
      threadPauseActionFor(data(block: threadBlock()), 'user-1'),
      ThreadPauseAction.none,
    );

    ThreadEntity pausedOwner({String pausedByUserId = 'user-1'}) =>
        threadEntity(
          status: 'paused',
          pauseCauses: const ['owner'],
          pausedByUserId: pausedByUserId,
          pausedAt: threadTestCreatedAt,
        );

    expect(
      threadPauseActionFor(data(thread: pausedOwner()), 'user-1'),
      ThreadPauseAction.resume,
    );
    expect(
      threadPauseActionFor(
        data(thread: pausedOwner(pausedByUserId: 'user-2')),
        'user-1',
      ),
      ThreadPauseAction.none,
    );
    expect(
      threadPauseActionFor(
        data(
          thread: threadEntity(
            status: 'paused',
            pauseCauses: const ['owner', 'safety'],
            pausedByUserId: 'user-1',
            pausedAt: threadTestCreatedAt,
          ),
        ),
        'user-1',
      ),
      ThreadPauseAction.none,
    );
    expect(
      threadPauseActionFor(
        data(
          thread: threadEntity(
            status: 'paused',
            pauseCauses: const ['provider'],
          ),
        ),
        'user-1',
      ),
      ThreadPauseAction.none,
    );
    expect(
      threadPauseActionFor(data(thread: threadEntity()), 'stranger'),
      ThreadPauseAction.none,
    );
  });
}
