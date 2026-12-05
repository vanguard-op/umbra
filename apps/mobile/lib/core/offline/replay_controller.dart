import 'dart:convert';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../api/api_failure.dart';
import '../session/session_providers.dart';
import '../storage/outbox_store.dart';
import 'offline_providers.dart';

/// The result of one replay pass; the owning screen surfaces [lastFailure].
class ReplayState {
  const ReplayState({
    this.inProgress = false,
    this.lastFailure,
    this.lastReplayAt,
  });

  final bool inProgress;
  final ReplayFailure? lastFailure;
  final DateTime? lastReplayAt;

  ReplayState copyWith({
    bool? inProgress,
    ReplayFailure? lastFailure,
    DateTime? lastReplayAt,
    bool clearFailure = false,
  }) {
    return ReplayState(
      inProgress: inProgress ?? this.inProgress,
      lastFailure: clearFailure ? null : lastFailure ?? this.lastFailure,
      lastReplayAt: lastReplayAt ?? this.lastReplayAt,
    );
  }
}

class ReplayFailure {
  const ReplayFailure({required this.entry, required this.failure});

  final OutboxEntry entry;
  final ApiFailure failure;
}

/// Replays the outbox in order when connectivity returns.
///
/// A network or server failure stops the pass and keeps the remaining writes;
/// a rejected client failure removes that write and records it so the screen
/// that owns it can show the error (mobile area rules).
class OutboxReplayController extends Notifier<ReplayState> {
  @override
  ReplayState build() => const ReplayState();

  Future<void> replay() async {
    if (state.inProgress) {
      return;
    }
    final entries = ref.read(outboxControllerProvider).value;
    if (entries == null || entries.isEmpty) {
      return;
    }

    state = state.copyWith(inProgress: true, clearFailure: true);
    final client = ref.read(apiClientProvider);
    final outbox = ref.read(outboxControllerProvider.notifier);

    for (final entry in entries) {
      Object? body;
      if (entry.body != null) {
        try {
          body = jsonDecode(entry.body!);
        } on FormatException {
          await outbox.remove(entry.id);
          state = state.copyWith(
            lastFailure: ReplayFailure(
              entry: entry,
              failure: const MalformedResponseFailure(
                detail: 'The queued write could not be decoded.',
              ),
            ),
          );
          continue;
        }
      }

      try {
        await client.send(
          method: entry.method,
          path: entry.path,
          body: body,
          idempotencyKey: entry.idempotencyKey,
        );
        await outbox.remove(entry.id);
      } on ApiException catch (error) {
        if (_isRetryable(error.failure)) {
          await outbox.recordAttempt(entry.id);
          break;
        }
        await outbox.remove(entry.id);
        state = state.copyWith(
          lastFailure: ReplayFailure(entry: entry, failure: error.failure),
        );
      }
    }

    state = state.copyWith(
      inProgress: false,
      lastReplayAt: DateTime.now().toUtc(),
    );
  }

  bool _isRetryable(ApiFailure failure) =>
      failure is NetworkFailure ||
      failure is ServerFailure ||
      failure is RateLimitedFailure;
}
