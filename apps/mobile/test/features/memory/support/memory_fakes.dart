import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/features/memory/data/memory_api.dart';
import 'package:umbra/features/memory/data/memory_cache.dart';
import 'package:umbra/features/memory/data/memory_models.dart';

final memoryTestNow = DateTime.utc(2026, 12, 5, 12);

ShadowMemory shadowMemory(
  String id, {
  String kind = 'preference',
  String content = 'Prefers morning calls.',
  String? sourceThreadId,
  String? sourceMessageId,
  String status = 'active',
  DateTime? updatedAt,
}) {
  return ShadowMemory(
    id: id,
    shadowId: 'shadow-1',
    kind: kind,
    content: content,
    sourceThreadId: sourceThreadId,
    sourceMessageId: sourceMessageId,
    confidence: 0.9,
    status: status,
    createdAt: memoryTestNow,
    updatedAt: updatedAt ?? memoryTestNow,
  );
}

/// A scripted C-001 memory API with no network.
class FakeMemoryApi implements MemoryApi {
  FakeMemoryApi({
    List<ShadowMemory>? memories,
    this.listFailure,
    this.writeFailure,
    this.deleteFailure,
  }) : memories = memories ?? [];

  List<ShadowMemory> memories;
  ApiFailure? listFailure;
  ApiFailure? writeFailure;
  ApiFailure? deleteFailure;

  int listCalls = 0;
  int createCalls = 0;
  int updateCalls = 0;
  int deleteCalls = 0;

  String? lastListedStatus;
  String? lastCreatedKind;
  String? lastCreatedContent;
  String? lastUpdatedContent;
  String? lastUpdatedStatus;
  final List<String> deletedIds = [];

  @override
  Future<ShadowMemoryPage> list({String? status, int limit = 100}) async {
    listCalls++;
    lastListedStatus = status;
    if (listFailure != null) {
      throw ApiException(listFailure!);
    }
    final items = status == null
        ? List.of(memories)
        : [
            for (final memory in memories)
              if (memory.status == status) memory,
          ];
    return ShadowMemoryPage(items: items, nextCursor: null);
  }

  @override
  Future<ShadowMemory> create({
    required String kind,
    required String content,
  }) async {
    createCalls++;
    lastCreatedKind = kind;
    lastCreatedContent = content;
    if (writeFailure != null) {
      throw ApiException(writeFailure!);
    }
    final created = shadowMemory('memory-new', kind: kind, content: content);
    memories = [created, ...memories];
    return created;
  }

  @override
  Future<ShadowMemory> update(
    String memoryId, {
    String? content,
    String? status,
  }) async {
    updateCalls++;
    lastUpdatedContent = content;
    lastUpdatedStatus = status;
    if (writeFailure != null) {
      throw ApiException(writeFailure!);
    }
    final existing = memories.firstWhere(
      (memory) => memory.id == memoryId,
      orElse: () => throw const ApiException(NotFoundFailure()),
    );
    final updated = existing.copyWith(
      content: content ?? existing.content,
      status: status ?? existing.status,
      updatedAt: memoryTestNow,
    );
    memories = [
      for (final memory in memories)
        if (memory.id == updated.id) updated else memory,
    ];
    return updated;
  }

  @override
  Future<void> delete(String memoryId) async {
    deleteCalls++;
    deletedIds.add(memoryId);
    if (deleteFailure != null) {
      throw ApiException(deleteFailure!);
    }
    memories = [
      for (final memory in memories)
        if (memory.id != memoryId) memory,
    ];
  }
}

/// An in-memory memory cache so a widget test never touches preferences.
class FakeMemoryCache implements MemoryCache {
  FakeMemoryCache({this.page});

  ShadowMemoryPage? page;

  @override
  Future<ShadowMemoryPage?> read() async => page;

  @override
  Future<void> write(ShadowMemoryPage value) async {
    page = value;
  }
}
