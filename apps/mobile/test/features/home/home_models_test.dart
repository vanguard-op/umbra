import 'package:flutter_test/flutter_test.dart';
import 'package:json_annotation/json_annotation.dart';
import 'package:umbra/features/home/data/home_models.dart';

/// C-001 ThreadListItem projects a ThreadMessage wrapper. A thread row with a
/// last message must parse; before the wrapper was modelled, Home and
/// Conversations failed on every non-empty thread.
void main() {
  test('parses a thread row with the wrapped last message and a hold', () {
    final page = ThreadPage.fromJson({
      'items': [
        {
          'thread': {
            'id': 'thread-1',
            'kind': 'shadow_shadow',
            'status': 'active',
            'disclosureState': 'labeled',
            'createdAt': '2026-12-05T10:00:00Z',
            'lastMessageAt': '2026-12-05T10:00:00Z',
          },
          'counterpart': {'id': 'user-1', 'displayName': 'Ravi Menon'},
          'lastMessage': {
            'message': {
              'id': 'message-1',
              'threadId': 'thread-1',
              'senderType': 'shadow',
              'body': 'Saturday at ten works.',
              'disclosureLabel': 'Sable, an agent',
              'status': 'held',
              'createdAt': '2026-12-05T10:00:00Z',
            },
            'hold': {
              'id': 'hold-1',
              'messageId': 'message-1',
              'category': 'self_harm',
              'severity': 0.9,
              'reason': 'Review needed',
              'status': 'held',
              'createdAt': '2026-12-05T10:00:00Z',
            },
          },
          'waitingForOwner': false,
          'pendingDecision': null,
        },
      ],
      'nextCursor': null,
    });

    final item = page.items.single;
    expect(item.lastMessage?.message.body, 'Saturday at ten works.');
    expect(item.lastMessage?.message.status, 'held');
  });

  Map<String, Object?> rowJson({Object? pendingDecision = _absent}) => {
    'thread': {
      'id': 'thread-1',
      'kind': 'shadow_shadow',
      'status': 'active',
      'disclosureState': 'labeled',
      'createdAt': '2026-12-05T10:00:00Z',
      'lastMessageAt': '2026-12-05T10:00:00Z',
    },
    'waitingForOwner': pendingDecision != null,
    if (!identical(pendingDecision, _absent))
      'pendingDecision': pendingDecision,
  };

  test('parses the pending decision a waiting row names', () {
    final page = ThreadPage.fromJson({
      'items': [
        rowJson(
          pendingDecision: {
            'approvalId': 'approval-1',
            'actionDescription': 'Book the deposit for the venue',
            'actionCategory': 'purchase',
            'costCents': 2500,
            'currency': 'USD',
            'expiresAt': '2026-12-05T18:00:00Z',
          },
        ),
      ],
      'nextCursor': null,
    });

    final decision = page.items.single.pendingDecision;
    expect(decision, isNotNull);
    expect(decision!.actionDescription, 'Book the deposit for the venue');
    expect(decision.actionCategory, 'purchase');
    expect(decision.costCents, 2500);
    expect(decision.currency, 'USD');
    expect(decision.expiresAt, DateTime.utc(2026, 12, 5, 18));
  });

  test('an explicit null pending decision is a quiet row', () {
    final page = ThreadPage.fromJson({
      'items': [rowJson(pendingDecision: null)],
      'nextCursor': null,
    });

    expect(page.items.single.pendingDecision, isNull);
  });

  test('a missing pending decision is a parse error', () {
    expect(
      () => ThreadPage.fromJson({
        'items': [rowJson()],
        'nextCursor': null,
      }),
      throwsA(isA<MissingRequiredKeysException>()),
    );
  });
  test('parses the pause causes, pauser, and pause time on a thread row', () {
    final page = ThreadPage.fromJson({
      'items': [
        {
          'thread': {
            'id': 'thread-1',
            'kind': 'shadow_shadow',
            'status': 'paused',
            'pauseCauses': ['owner', 'safety'],
            'pausedByUserId': 'user-9',
            'pausedAt': '2026-12-05T10:00:00Z',
            'disclosureState': 'labeled',
            'createdAt': '2026-12-04T10:00:00Z',
            'lastMessageAt': '2026-12-05T09:00:00Z',
          },
          'waitingForOwner': false,
          'pendingDecision': null,
        },
      ],
      'nextCursor': null,
    });

    final thread = page.items.single.thread;
    expect(thread.pauseCauses, ['owner', 'safety']);
    expect(thread.pausedByUserId, 'user-9');
    expect(thread.pausedAt, DateTime.utc(2026, 12, 5, 10));
    expect(thread.effectivePauseCauses, {'owner', 'safety'});
  });

  test('a paused thread recorded without causes reads as a safety review', () {
    final page = ThreadPage.fromJson({
      'items': [
        {
          'thread': {
            'id': 'thread-1',
            'kind': 'shadow_shadow',
            'status': 'paused',
            'disclosureState': 'labeled',
            'createdAt': '2026-12-04T10:00:00Z',
            'lastMessageAt': '2026-12-05T09:00:00Z',
          },
          'waitingForOwner': false,
          'pendingDecision': null,
        },
      ],
      'nextCursor': null,
    });

    expect(page.items.single.thread.effectivePauseCauses, {'safety'});
  });
}

const Object _absent = Object();
