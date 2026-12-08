import 'package:flutter_test/flutter_test.dart';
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
        },
      ],
      'nextCursor': null,
    });

    final item = page.items.single;
    expect(item.lastMessage?.message.body, 'Saturday at ten works.');
    expect(item.lastMessage?.message.status, 'held');
  });
}
