import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../data/memory_models.dart';
import '../data/memory_providers.dart';

/// The composed Shadow Memory read (Screen 17).
class MemoryData {
  const MemoryData({
    required this.memories,
    required this.failed,
    required this.offline,
  });

  final List<ShadowMemory> memories;
  final bool failed;
  final bool offline;

  MemoryData copyWith({
    List<ShadowMemory>? memories,
    bool? failed,
    bool? offline,
  }) {
    return MemoryData(
      memories: memories ?? this.memories,
      failed: failed ?? this.failed,
      offline: offline ?? this.offline,
    );
  }
}

enum MemoryWriteStatus { success, failure }

class MemoryWriteResult {
  const MemoryWriteResult._(this.status, {this.memory, this.failure});

  factory MemoryWriteResult.success(ShadowMemory memory) =>
      MemoryWriteResult._(MemoryWriteStatus.success, memory: memory);

  factory MemoryWriteResult.failure(ApiFailure failure) =>
      MemoryWriteResult._(MemoryWriteStatus.failure, failure: failure);

  final MemoryWriteStatus status;
  final ShadowMemory? memory;
  final ApiFailure? failure;
}

/// Screen 17's read and writes (FEAT-002, C-001).
///
/// A successful write updates the in-memory list and the offline snapshot, so
/// the edited statement is what the owner sees and what a later offline visit
/// reads.
class MemoryController extends AsyncNotifier<MemoryData> {
  @override
  Future<MemoryData> build() async {
    final online = ref.watch(isOnlineProvider) != false;
    ref.watch(sessionStateProvider);
    return _load(online: online);
  }

  Future<MemoryData> _load({required bool online}) async {
    final cache = ref.read(memoryCacheProvider);

    if (!online) {
      final cached = await cache.read();
      return MemoryData(
        memories: cached?.items ?? const [],
        failed: false,
        offline: true,
      );
    }

    final api = ref.read(memoryApiProvider);
    try {
      final page = await api.list();
      await cache.write(page);
      return MemoryData(memories: page.items, failed: false, offline: false);
    } on ApiException {
      final cached = await cache.read();
      return MemoryData(
        memories: cached?.items ?? const [],
        failed: true,
        offline: false,
      );
    }
  }

  /// Reloads the list after a failed read (Screen 17 retry).
  Future<void> retry() async {
    state = const AsyncLoading();
    state = await AsyncValue.guard(build);
  }

  Future<MemoryWriteResult> create({
    required String kind,
    required String content,
  }) async {
    try {
      final memory = await ref
          .read(memoryApiProvider)
          .create(kind: kind, content: content.trim());
      final current = state.value;
      if (current != null) {
        await _replace([memory, ...current.memories]);
      }
      return MemoryWriteResult.success(memory);
    } on ApiException catch (error) {
      return MemoryWriteResult.failure(error.failure);
    }
  }

  /// Corrects a statement, or confirms it when [confirm] is true (FEAT-002).
  ///
  /// Confirming sends the active status; the server records the prior text as
  /// corrected when the content changed.
  Future<MemoryWriteResult> correct(
    ShadowMemory memory, {
    required String content,
    bool confirm = false,
  }) async {
    try {
      final updated = await ref
          .read(memoryApiProvider)
          .update(
            memory.id,
            content: content.trim(),
            status: confirm ? 'active' : null,
          );
      final current = state.value;
      if (current != null) {
        await _replace([
          for (final item in current.memories)
            if (item.id == updated.id) updated else item,
        ]);
      }
      return MemoryWriteResult.success(updated);
    } on ApiException catch (error) {
      return MemoryWriteResult.failure(error.failure);
    }
  }

  /// Removes a memory from the owner's list immediately (FEAT-002).
  Future<MemoryWriteResult> delete(ShadowMemory memory) async {
    try {
      await ref.read(memoryApiProvider).delete(memory.id);
      final current = state.value;
      if (current != null) {
        await _replace([
          for (final item in current.memories)
            if (item.id != memory.id) item,
        ]);
      }
      return MemoryWriteResult.success(memory);
    } on ApiException catch (error) {
      return MemoryWriteResult.failure(error.failure);
    }
  }

  Future<void> _replace(List<ShadowMemory> memories) async {
    final current = state.value;
    if (current == null) {
      return;
    }
    state = AsyncData(current.copyWith(memories: memories, failed: false));
    await ref
        .read(memoryCacheProvider)
        .write(ShadowMemoryPage(items: memories, nextCursor: null));
  }
}

final memoryControllerProvider =
    AsyncNotifierProvider<MemoryController, MemoryData>(
      MemoryController.new,
      retry: (retryCount, error) => null,
    );
