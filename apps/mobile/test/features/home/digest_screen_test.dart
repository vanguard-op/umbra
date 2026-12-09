import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/features/home/data/digest_models.dart';
import 'package:umbra/features/home/presentation/digest_format.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/digest_screen_harness.dart';
import 'support/home_fakes.dart';
import 'support/home_screen_harness.dart';

class _PendingDigestApi extends FakeHomeApi {
  final _digests = Completer<DigestPage>();

  @override
  Future<DigestPage> listDigests({String? cursor, int limit = 10}) =>
      _digests.future;
}

void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  DigestPreference preference({int? hour = 9, String? quietEnd}) =>
      DigestPreference(digestHour: hour, quietStart: '21:00', quietEnd: quietEnd);

  testWidgets('loading shows skeleton category groups', (tester) async {
    await pumpDigest(tester, api: _PendingDigestApi(), settle: false);

    expect(find.bySemanticsLabel(l10n.digestLoading), findsOneWidget);
    expect(find.text(l10n.digestEmptyHeadline), findsNothing);
  });

  testWidgets('empty names the next digest and opens notification settings', (
    tester,
  ) async {
    await pumpDigest(
      tester,
      api: FakeHomeApi(digests: const [], quietEnd: '07:00'),
    );

    expect(find.text(l10n.digestEmptyHeadline), findsOneWidget);
    expect(
      find.text(
        digestNextDueLabel(
          l10n,
          preference(),
          'Etc/UTC',
          homeTestNow,
        ),
      ),
      findsOneWidget,
    );

    await tester.ensureVisible(find.text(l10n.digestEmptyAction));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.digestEmptyAction));
    await tester.pumpAndSettle();

    expect(find.text('settings destination'), findsOneWidget);
  });

  testWidgets('empty day names the quiet period and the last digest', (
    tester,
  ) async {
    final item = digestItem('item-1', category: 'resolved_thread');
    final digest = digestView(
      'digest-1',
      periodEnd: DateTime.utc(2026, 12, 4, 9),
      items: [item],
      counts: const DigestCounts(
        resolvedThread: 1,
        executedAction: 0,
        pendingApproval: 0,
        unfinished: 0,
      ),
    );
    await pumpDigest(
      tester,
      api: FakeHomeApi(
        digests: [digest],
        threadDetails: {'thread-1': digestThread('thread-1')},
      ),
    );

    expect(find.text(l10n.digestEmptyDayHeadline), findsOneWidget);
    expect(find.text(l10n.digestEmptyDayBody), findsOneWidget);
    expect(find.text(l10n.digestLastDigest), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(
      find.text(digestPeriodLabel(l10n, digest, 'Etc/UTC')),
      findsOneWidget,
    );
  });

  testWidgets('held names when delivery resumes and still shows its items', (
    tester,
  ) async {
    final item = digestItem(
      'item-1',
      category: 'pending_approval',
      targetType: 'action',
      targetId: 'action-1',
    );
    final digest = digestView(
      'digest-1',
      state: 'held',
      items: [item],
      counts: const DigestCounts(
        resolvedThread: 0,
        executedAction: 0,
        pendingApproval: 1,
        unfinished: 0,
      ),
    );
    await pumpDigest(
      tester,
      api: FakeHomeApi(
        digests: [digest],
        quietEnd: '07:00',
        actionDetails: {'action-1': digestAction('action-1')},
      ),
    );

    expect(find.text(l10n.digestHeldNotice('07:00')), findsOneWidget);
    expect(find.text('Move the planning call to ten'), findsOneWidget);
  });

  testWidgets('a failed digest offers Retry, which asks for a rebuild', (
    tester,
  ) async {
    final api = FakeHomeApi(digests: [digestView('digest-1', state: 'failed')]);
    await pumpDigest(tester, api: api);

    expect(find.text(l10n.digestFailedNotice), findsOneWidget);
    await tester.ensureVisible(find.text(l10n.digestRetry));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.digestRetry));
    await tester.pumpAndSettle();

    expect(api.digestRetryCalls, 1);
  });

  testWidgets('a failed read shows an inline error with retry', (tester) async {
    final api = FakeHomeApi(digestError: true);
    await pumpDigest(tester, api: api);

    expect(find.text(l10n.digestErrorHeadline), findsOneWidget);
    expect(find.text(l10n.retryLabel), findsOneWidget);

    await tester.tap(find.text(l10n.retryLabel));
    await tester.pumpAndSettle();
    expect(api.digestCalls, greaterThan(0));
  });

  testWidgets('offline shows the last cached digest with a stale notice', (
    tester,
  ) async {
    final item = digestItem('item-1', category: 'resolved_thread');
    final digest = digestView(
      'digest-1',
      items: [item],
      counts: const DigestCounts(
        resolvedThread: 1,
        executedAction: 0,
        pendingApproval: 0,
        unfinished: 0,
      ),
    );
    final snapshot = DigestScreenSnapshot(
      digest: digest,
      earlier: const [],
      rows: [
        DigestRow(
          item: item,
          state: DigestRowState.ready,
          name: 'Ravi Menon',
          threadKind: 'shadow_shadow',
          threadStatus: 'closed',
        ),
      ],
      preference: preference(),
      emptyDay: false,
      loadedAt: homeTestNow,
    );
    await pumpDigest(
      tester,
      online: false,
      cache: FakeHomeCache(digestScreen: snapshot),
    );

    expect(find.text(l10n.digestOfflineNotice), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);
  });

  testWidgets('grouped collapses each category to its count until opened', (
    tester,
  ) async {
    final items = <DigestItem>[];
    final actions = <String, DigestActionDetail>{};
    for (var index = 0; index < 21; index++) {
      items.add(
        digestItem(
          'item-$index',
          category: 'executed_action',
          targetType: 'action',
          targetId: 'action-$index',
        ),
      );
      actions['action-$index'] = digestAction(
        'action-$index',
        description: 'Action $index',
      );
    }
    await pumpDigest(
      tester,
      api: FakeHomeApi(
        digests: [
          digestView(
            'digest-1',
            items: items,
            counts: const DigestCounts(
              resolvedThread: 0,
              executedAction: 21,
              pendingApproval: 0,
              unfinished: 0,
            ),
          ),
        ],
        actionDetails: actions,
      ),
    );

    expect(find.text(l10n.digestGroupedHint), findsOneWidget);
    expect(find.text('Action 0'), findsNothing);
    expect(find.text(l10n.digestItemCount(21)), findsOneWidget);

    await tester.tap(find.text(l10n.digestCategoryExecutedAction));
    await tester.pumpAndSettle();

    expect(find.text('Action 0'), findsOneWidget);
  });

  testWidgets('a stale approval leads the digest and names its wait', (
    tester,
  ) async {
    final stale = digestItem(
      'item-approval',
      category: 'pending_approval',
      targetType: 'action',
      targetId: 'action-approval',
      occurredAt: DateTime.utc(2026, 12, 3, 12),
    );
    final thread = digestItem(
      'item-thread',
      category: 'resolved_thread',
      targetId: 'thread-1',
      occurredAt: DateTime.utc(2026, 12, 5, 8),
    );
    await pumpDigest(
      tester,
      api: FakeHomeApi(
        digests: [
          digestView(
            'digest-1',
            items: [thread, stale],
            counts: const DigestCounts(
              resolvedThread: 1,
              executedAction: 0,
              pendingApproval: 1,
              unfinished: 0,
            ),
          ),
        ],
        threadDetails: {'thread-1': digestThread('thread-1')},
        actionDetails: {
          'action-approval': digestAction(
            'action-approval',
            description: 'Approve the deposit',
            status: 'proposed',
          ),
        },
      ),
    );

    expect(
      find.text(l10n.digestWaited(l10n.digestShortDays(2))),
      findsOneWidget,
    );
    final approvalY = tester
        .getTopLeft(find.text('Approve the deposit'))
        .dy;
    final threadY = tester.getTopLeft(find.text('Ravi Menon')).dy;
    expect(approvalY, lessThan(threadY));
  });

  testWidgets('an unavailable item keeps its place and opens nothing', (
    tester,
  ) async {
    final item = digestItem(
      'item-1',
      category: 'executed_action',
      targetType: 'action',
      targetId: 'missing-action',
    );
    await pumpDigest(
      tester,
      api: FakeHomeApi(
        digests: [
          digestView(
            'digest-1',
            items: [item],
            counts: const DigestCounts(
              resolvedThread: 0,
              executedAction: 1,
              pendingApproval: 0,
              unfinished: 0,
            ),
          ),
        ],
      ),
    );

    expect(find.text(l10n.digestRowGone), findsOneWidget);
    await tester.ensureVisible(find.text(l10n.digestRowGone));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.digestRowGone));
    await tester.pumpAndSettle();

    expect(find.text('action destination'), findsNothing);
  });

  testWidgets('a thread row opens the thread', (tester) async {
    final item = digestItem('item-1', category: 'resolved_thread');
    await pumpDigest(
      tester,
      api: FakeHomeApi(
        digests: [
          digestView(
            'digest-1',
            items: [item],
            counts: const DigestCounts(
              resolvedThread: 1,
              executedAction: 0,
              pendingApproval: 0,
              unfinished: 0,
            ),
          ),
        ],
        threadDetails: {'thread-1': digestThread('thread-1')},
      ),
    );

    await tester.tap(find.text('Ravi Menon'));
    await tester.pumpAndSettle();

    expect(find.text('thread destination'), findsOneWidget);
  });

  testWidgets('an action row opens Action Detail', (tester) async {
    final item = digestItem(
      'item-1',
      category: 'executed_action',
      targetType: 'action',
      targetId: 'action-1',
    );
    await pumpDigest(
      tester,
      api: FakeHomeApi(
        digests: [
          digestView(
            'digest-1',
            items: [item],
            counts: const DigestCounts(
              resolvedThread: 0,
              executedAction: 1,
              pendingApproval: 0,
              unfinished: 0,
            ),
          ),
        ],
        actionDetails: {
          'action-1': digestAction(
            'action-1',
            description: 'Sent the invoice',
          ),
        },
      ),
    );

    await tester.tap(find.text('Sent the invoice'));
    await tester.pumpAndSettle();

    expect(find.text('action destination'), findsOneWidget);
  });

  testWidgets('the earlier selector opens a previous digest', (tester) async {
    final latest = digestView('digest-2');
    final earlier = digestView(
      'digest-1',
      periodEnd: DateTime.utc(2026, 12, 4, 9),
    );
    await pumpDigest(
      tester,
      api: FakeHomeApi(digests: [latest, earlier]),
    );

    expect(find.text(l10n.digestEarlierHeading), findsOneWidget);
    final label = digestEarlierLabel(l10n, earlier, 'Etc/UTC');
    expect(find.text(label), findsOneWidget);

    await tester.tap(find.text(label));
    await tester.pumpAndSettle();

    expect(
      find.text(digestBuiltLabel(l10n, earlier, 'Etc/UTC')),
      findsOneWidget,
    );
  });

  testWidgets('a single digest has no earlier selector', (tester) async {
    await pumpDigest(
      tester,
      api: FakeHomeApi(digests: [digestView('digest-1')]),
    );

    expect(find.text(l10n.digestEarlierHeading), findsNothing);
  });

  testWidgets('the full-log link opens the action log over the digest range', (
    tester,
  ) async {
    final digest = digestView(
      'digest-1',
      periodStart: DateTime.utc(2026, 12, 4, 9),
      periodEnd: DateTime.utc(2026, 12, 5, 9),
    );
    await pumpDigest(tester, api: FakeHomeApi(digests: [digest]));

    await tester.ensureVisible(find.text(l10n.digestFullLog));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.digestFullLog));
    await tester.pumpAndSettle();

    expect(find.textContaining('/activity?range=custom'), findsOneWidget);
    expect(find.textContaining('start=2026-12-04'), findsOneWidget);
    expect(find.textContaining('end=2026-12-05'), findsOneWidget);
  });
  testWidgets('the digest composes at each device class and theme', (
    tester,
  ) async {
    final items = [
      digestItem(
        'item-approval',
        category: 'pending_approval',
        targetType: 'action',
        targetId: 'action-approval',
      ),
      digestItem('item-thread', category: 'resolved_thread'),
      digestItem(
        'item-action',
        category: 'executed_action',
        targetType: 'action',
        targetId: 'action-executed',
      ),
      digestItem(
        'item-unfinished',
        category: 'unfinished',
        targetType: 'action',
        targetId: 'action-failed',
      ),
    ];
    final api = FakeHomeApi(
      digests: [
        digestView(
          'digest-1',
          state: 'held',
          items: items,
          counts: const DigestCounts(
            resolvedThread: 1,
            executedAction: 1,
            pendingApproval: 1,
            unfinished: 1,
          ),
        ),
      ],
      quietEnd: '07:00',
      threadDetails: {'thread-1': digestThread('thread-1')},
      actionDetails: {
        'action-approval': digestAction(
          'action-approval',
          description: 'Approve the deposit',
          status: 'proposed',
        ),
        'action-executed': digestAction(
          'action-executed',
          description: 'Sent the invoice',
        ),
        'action-failed': digestAction(
          'action-failed',
          description: 'Book the room',
          status: 'failed',
          failureReason: 'The calendar refused the request.',
        ),
      },
    );

    for (final size in [const Size(390, 844), const Size(834, 1112)]) {
      for (final brightness in [Brightness.light, Brightness.dark]) {
        await pumpDigest(
          tester,
          api: api,
          size: size,
          brightness: brightness,
        );
        expect(tester.takeException(), isNull, reason: '$size $brightness');
        expect(find.text(l10n.digestTitle), findsOneWidget);
      }
    }
  });

  testWidgets('the digest survives the largest text scale', (tester) async {
    await pumpDigest(
      tester,
      api: FakeHomeApi(
        digests: [
          digestView(
            'digest-1',
            items: [
              digestItem(
                'item-approval',
                category: 'pending_approval',
                targetType: 'action',
                targetId: 'action-1',
                occurredAt: DateTime.utc(2026, 12, 3, 12),
              ),
            ],
            counts: const DigestCounts(
              resolvedThread: 0,
              executedAction: 0,
              pendingApproval: 1,
              unfinished: 0,
            ),
          ),
        ],
        actionDetails: {'action-1': digestAction('action-1')},
      ),
      textScale: 2,
    );

    expect(tester.takeException(), isNull);
  });
  testWidgets('opening the digest emits digest_viewed with the saved hour', (
    tester,
  ) async {
    final telemetry = RecordingTelemetryClient();
    await pumpDigest(
      tester,
      api: FakeHomeApi(digests: [digestView('digest-1')]),
      telemetry: telemetry,
    );

    expect(
      telemetry.events.where((event) => event.name == 'digest_viewed'),
      hasLength(1),
    );
    expect(telemetry.events.last.properties, {'digestHour': 9});
  });
}
