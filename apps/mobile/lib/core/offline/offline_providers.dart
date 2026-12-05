import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../storage/outbox_store.dart';
import 'outbox_controller.dart';
import 'replay_controller.dart';

final outboxStoreProvider = Provider<OutboxStore>(
  (ref) => SharedPreferencesOutboxStore(),
);

final outboxControllerProvider =
    AsyncNotifierProvider<OutboxController, List<OutboxEntry>>(
      OutboxController.new,
    );

final outboxReplayProvider =
    NotifierProvider<OutboxReplayController, ReplayState>(
      OutboxReplayController.new,
    );

/// Number of writes waiting to send, used by the shell's queued notice.
final outboxPendingCountProvider = Provider<int>((ref) {
  return ref.watch(outboxControllerProvider).value?.length ?? 0;
});
