import 'package:freezed_annotation/freezed_annotation.dart';

part 'memory_models.freezed.dart';
part 'memory_models.g.dart';

/// One fact, preference, boundary, or relationship note the shadow may use
/// (`docs/Umbra/schema.md` ShadowMemory, C-001, Screen 17, FEAT-002).
@freezed
abstract class ShadowMemory with _$ShadowMemory {
  const factory ShadowMemory({
    required String id,
    required String shadowId,
    required String kind,
    required String content,
    String? sourceThreadId,
    String? sourceMessageId,
    required double confidence,
    required String status,
    required DateTime createdAt,
    required DateTime updatedAt,
  }) = _ShadowMemory;

  factory ShadowMemory.fromJson(Map<String, Object?> json) =>
      _$ShadowMemoryFromJson(json);
}

/// A cursor page of the owner's memories, newest first (C-001
/// ShadowMemoryPage).
@freezed
abstract class ShadowMemoryPage with _$ShadowMemoryPage {
  const factory ShadowMemoryPage({
    required List<ShadowMemory> items,
    String? nextCursor,
  }) = _ShadowMemoryPage;

  factory ShadowMemoryPage.fromJson(Map<String, Object?> json) =>
      _$ShadowMemoryPageFromJson(json);
}
