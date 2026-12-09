import 'home_models.dart';

/// The digest slice of C-001: the owner's digests, their items, category
/// counts, and the live targets each item opens (Screen 27, FEAT-012).
///
/// A digest item names only its category, target, and when the activity
/// happened; Screen 27 reads the participant and result live from the thread or
/// action so the digest never duplicates stale copy (C-001 `GET /v1/digests`).
///
/// The classes are written by hand rather than generated so the cache snapshot
/// the Offline state replays stays in one file with the wire shapes it mirrors.

/// One thread, action, or waiting approval a digest lists
/// (C-001 DigestItem).
class DigestItem {
  const DigestItem({
    required this.id,
    required this.digestId,
    required this.category,
    required this.targetType,
    required this.targetId,
    required this.occurredAt,
  });

  final String id;
  final String digestId;

  /// resolved_thread, executed_action, pending_approval, or unfinished.
  final String category;

  /// thread or action.
  final String targetType;
  final String targetId;
  final DateTime occurredAt;

  factory DigestItem.fromJson(Map<String, Object?> json) {
    return DigestItem(
      id: _string(json, 'id'),
      digestId: _string(json, 'digestId'),
      category: _string(json, 'category'),
      targetType: _string(json, 'targetType'),
      targetId: _string(json, 'targetId'),
      occurredAt: _time(json, 'occurredAt'),
    );
  }

  Map<String, Object?> toJson() => {
    'id': id,
    'digestId': digestId,
    'category': category,
    'targetType': targetType,
    'targetId': targetId,
    'occurredAt': occurredAt.toUtc().toIso8601String(),
  };
}

/// The category sizes a digest carries (C-001 DigestCounts).
class DigestCounts {
  const DigestCounts({
    required this.resolvedThread,
    required this.executedAction,
    required this.pendingApproval,
    required this.unfinished,
  });

  final int resolvedThread;
  final int executedAction;
  final int pendingApproval;
  final int unfinished;

  static const empty = DigestCounts(
    resolvedThread: 0,
    executedAction: 0,
    pendingApproval: 0,
    unfinished: 0,
  );

  int countFor(String category) {
    return switch (category) {
      'resolved_thread' => resolvedThread,
      'executed_action' => executedAction,
      'pending_approval' => pendingApproval,
      'unfinished' => unfinished,
      _ => 0,
    };
  }

  bool get hasAny =>
      resolvedThread > 0 ||
      executedAction > 0 ||
      pendingApproval > 0 ||
      unfinished > 0;

  factory DigestCounts.fromJson(Map<String, Object?> json) {
    return DigestCounts(
      resolvedThread: _int(json, 'resolvedThread'),
      executedAction: _int(json, 'executedAction'),
      pendingApproval: _int(json, 'pendingApproval'),
      unfinished: _int(json, 'unfinished'),
    );
  }

  Map<String, Object?> toJson() => {
    'resolvedThread': resolvedThread,
    'executedAction': executedAction,
    'pendingApproval': pendingApproval,
    'unfinished': unfinished,
  };
}

/// One digest with its items and category counts (C-001 DigestView).
class DigestView {
  const DigestView({
    required this.id,
    required this.userId,
    required this.periodStart,
    required this.periodEnd,
    required this.generatedAt,
    required this.state,
    required this.deliveredAt,
    required this.items,
    required this.counts,
  });

  final String id;
  final String userId;
  final DateTime periodStart;
  final DateTime periodEnd;
  final DateTime generatedAt;

  /// held, delivered, or failed.
  final String state;
  final DateTime? deliveredAt;
  final List<DigestItem> items;
  final DigestCounts counts;

  bool get held => state == 'held';
  bool get failed => state == 'failed';

  /// More than 20 items groups each category to its count (Screen 27 Grouped).
  bool get grouped => items.length > 20;

  factory DigestView.fromJson(Map<String, Object?> json) {
    final rawItems = json['items'];
    if (rawItems is! List) {
      throw const FormatException('items is not a list.');
    }
    final rawCounts = json['counts'];
    if (rawCounts is! Map) {
      throw const FormatException('counts is not an object.');
    }
    return DigestView(
      id: _string(json, 'id'),
      userId: _string(json, 'userId'),
      periodStart: _time(json, 'periodStart'),
      periodEnd: _time(json, 'periodEnd'),
      generatedAt: _time(json, 'generatedAt'),
      state: _string(json, 'state'),
      deliveredAt: _optionalTime(json, 'deliveredAt'),
      items: [
        for (final item in rawItems)
          if (item is Map)
            DigestItem.fromJson(_objectMap(item))
          else
            throw const FormatException('a digest item is not an object.'),
      ],
      counts: DigestCounts.fromJson(_objectMap(rawCounts)),
    );
  }

  Map<String, Object?> toJson() => {
    'id': id,
    'userId': userId,
    'periodStart': periodStart.toUtc().toIso8601String(),
    'periodEnd': periodEnd.toUtc().toIso8601String(),
    'generatedAt': generatedAt.toUtc().toIso8601String(),
    'state': state,
    'deliveredAt': deliveredAt?.toUtc().toIso8601String(),
    'items': [for (final item in items) item.toJson()],
    'counts': counts.toJson(),
  };
}

/// A cursor page of digests, newest first (C-001 DigestPage).
class DigestPage {
  const DigestPage({required this.items, this.nextCursor});

  final List<DigestView> items;
  final String? nextCursor;

  factory DigestPage.fromJson(Map<String, Object?> json) {
    final rawItems = json['items'];
    if (rawItems is! List) {
      throw const FormatException('items is not a list.');
    }
    final cursor = json['nextCursor'];
    return DigestPage(
      items: [
        for (final item in rawItems)
          if (item is Map)
            DigestView.fromJson(_objectMap(item))
          else
            throw const FormatException('a digest is not an object.'),
      ],
      nextCursor: cursor is String ? cursor : null,
    );
  }

  Map<String, Object?> toJson() => {
    'items': [for (final item in items) item.toJson()],
    'nextCursor': nextCursor,
  };
}

/// The owner's digest and quiet-hours preference (C-001
/// NotificationPreference), reduced to the fields Screens 6 and 27 read.
class DigestPreference {
  const DigestPreference({this.digestHour, this.quietStart, this.quietEnd});

  /// The local hour the digest is sent, or null when the owner saved none.
  final int? digestHour;
  final String? quietStart;
  final String? quietEnd;

  bool get enabled => digestHour != null;

  factory DigestPreference.fromJson(Map<String, Object?> json) {
    final rawHour = json['digestHour'];
    int? hour;
    if (rawHour is num) {
      hour = rawHour.toInt();
      if (hour < 0 || hour > 23) {
        throw const FormatException('digestHour is outside 0-23.');
      }
    } else if (rawHour != null) {
      throw const FormatException('digestHour is not a number.');
    }
    return DigestPreference(
      digestHour: hour,
      quietStart: _optionalString(json, 'quietStart'),
      quietEnd: _optionalString(json, 'quietEnd'),
    );
  }

  Map<String, Object?> toJson() => {
    'digestHour': digestHour,
    'quietStart': quietStart,
    'quietEnd': quietEnd,
  };
}

/// One thread with the participant names a digest row needs
/// (C-001 ThreadDetail, reduced to Thread, ThreadParticipant, User, Shadow).
class DigestThreadDetail {
  const DigestThreadDetail({
    required this.id,
    required this.kind,
    required this.status,
    required this.pauseCauses,
    required this.lastMessageAt,
    required this.users,
    required this.shadowNames,
  });

  final String id;
  final String kind;
  final String status;
  final List<String> pauseCauses;
  final DateTime lastMessageAt;
  final List<UserSummary> users;
  final List<String> shadowNames;

  factory DigestThreadDetail.fromJson(Map<String, Object?> json) {
    final rawThread = json['thread'];
    if (rawThread is! Map) {
      throw const FormatException('thread is not an object.');
    }
    final thread = _objectMap(rawThread);
    final rawUsers = json['users'];
    final rawShadows = json['shadows'];
    return DigestThreadDetail(
      id: _string(thread, 'id'),
      kind: _string(thread, 'kind'),
      status: _string(thread, 'status'),
      pauseCauses: _stringList(thread, 'pauseCauses'),
      lastMessageAt: _time(thread, 'lastMessageAt'),
      users: [
        if (rawUsers is List)
          for (final user in rawUsers)
            if (user is Map) UserSummary.fromJson(_objectMap(user)),
      ],
      shadowNames: [
        if (rawShadows is List)
          for (final shadow in rawShadows)
            if (shadow is Map && shadow['name'] is String)
              shadow['name'] as String,
      ],
    );
  }
}

/// One action as a digest row reads it (C-001 Action), reduced to the fields
/// the row paints. It avoids carrying the action's parameters and version
/// history into a row that only names the service and result.
class DigestActionDetail {
  const DigestActionDetail({
    required this.id,
    required this.description,
    required this.targetService,
    required this.status,
    required this.createdAt,
    this.failureReason,
    this.executedAt,
  });

  final String id;
  final String description;
  final String targetService;
  final String status;
  final DateTime createdAt;
  final String? failureReason;
  final DateTime? executedAt;

  factory DigestActionDetail.fromJson(Map<String, Object?> json) {
    return DigestActionDetail(
      id: _string(json, 'id'),
      description: _string(json, 'description'),
      targetService: _string(json, 'targetService'),
      status: _string(json, 'status'),
      createdAt: _time(json, 'createdAt'),
      failureReason: _optionalString(json, 'failureReason'),
      executedAt: _optionalTime(json, 'executedAt'),
    );
  }
}

/// How much of an item's live target the digest could read.
enum DigestRowState {
  /// The thread or action was read and can open.
  ready,

  /// The target is gone (404); the row keeps its place and opens nothing.
  gone,

  /// The target read failed for another reason; the row names the failure.
  failed,
}

/// One digest item with the live target detail Screen 27 paints.
class DigestRow {
  const DigestRow({
    required this.item,
    required this.state,
    this.name,
    this.actionDescription,
    this.targetService,
    this.actionStatus,
    this.failureReason,
    this.threadKind,
    this.threadStatus,
    this.threadPauseCauses = const [],
  });

  final DigestItem item;
  final DigestRowState state;

  /// The other participant's display name, or the owner shadow's name.
  final String? name;
  final String? actionDescription;
  final String? targetService;
  final String? actionStatus;
  final String? failureReason;
  final String? threadKind;
  final String? threadStatus;
  final List<String> threadPauseCauses;

  bool get isReady => state == DigestRowState.ready;

  factory DigestRow.fromJson(Map<String, Object?> json) {
    final rawItem = json['item'];
    if (rawItem is! Map) {
      throw const FormatException('item is not an object.');
    }
    return DigestRow(
      item: DigestItem.fromJson(_objectMap(rawItem)),
      state: switch (json['state']) {
        'gone' => DigestRowState.gone,
        'failed' => DigestRowState.failed,
        _ => DigestRowState.ready,
      },
      name: _optionalString(json, 'name'),
      actionDescription: _optionalString(json, 'actionDescription'),
      targetService: _optionalString(json, 'targetService'),
      actionStatus: _optionalString(json, 'actionStatus'),
      failureReason: _optionalString(json, 'failureReason'),
      threadKind: _optionalString(json, 'threadKind'),
      threadStatus: _optionalString(json, 'threadStatus'),
      threadPauseCauses: _stringList(json, 'threadPauseCauses'),
    );
  }

  Map<String, Object?> toJson() => {
    'item': item.toJson(),
    'state': state.name,
    'name': name,
    'actionDescription': actionDescription,
    'targetService': targetService,
    'actionStatus': actionStatus,
    'failureReason': failureReason,
    'threadKind': threadKind,
    'threadStatus': threadStatus,
    'threadPauseCauses': threadPauseCauses,
  };
}

/// The latest digest and preference Home's card paints, cached for the
/// Offline state (Screen 6 Digest card).
class LatestDigestSnapshot {
  const LatestDigestSnapshot({this.digest, required this.preference});

  final DigestView? digest;
  final DigestPreference preference;

  factory LatestDigestSnapshot.fromJson(Map<String, Object?> json) {
    final rawDigest = json['digest'];
    final rawPreference = json['preference'];
    return LatestDigestSnapshot(
      digest: rawDigest is Map
          ? DigestView.fromJson(_objectMap(rawDigest))
          : null,
      preference: rawPreference is Map
          ? DigestPreference.fromJson(_objectMap(rawPreference))
          : const DigestPreference(),
    );
  }

  Map<String, Object?> toJson() => {
    'digest': digest?.toJson(),
    'preference': preference.toJson(),
  };
}

/// The digest Screen 27 last rendered, cached for its Offline state.
class DigestScreenSnapshot {
  const DigestScreenSnapshot({
    required this.digest,
    required this.earlier,
    required this.rows,
    required this.preference,
    required this.emptyDay,
    required this.loadedAt,
  });

  final DigestView? digest;
  final List<DigestView> earlier;
  final List<DigestRow> rows;
  final DigestPreference preference;
  final bool emptyDay;
  final DateTime loadedAt;

  factory DigestScreenSnapshot.fromJson(Map<String, Object?> json) {
    final rawDigest = json['digest'];
    final rawEarlier = json['earlier'];
    final rawRows = json['rows'];
    final rawPreference = json['preference'];
    return DigestScreenSnapshot(
      digest: rawDigest is Map
          ? DigestView.fromJson(_objectMap(rawDigest))
          : null,
      earlier: [
        if (rawEarlier is List)
          for (final item in rawEarlier)
            if (item is Map) DigestView.fromJson(_objectMap(item)),
      ],
      rows: [
        if (rawRows is List)
          for (final row in rawRows)
            if (row is Map) DigestRow.fromJson(_objectMap(row)),
      ],
      preference: rawPreference is Map
          ? DigestPreference.fromJson(_objectMap(rawPreference))
          : const DigestPreference(),
      emptyDay: json['emptyDay'] == true,
      loadedAt: _time(json, 'loadedAt'),
    );
  }

  Map<String, Object?> toJson() => {
    'digest': digest?.toJson(),
    'earlier': [for (final digest in earlier) digest.toJson()],
    'rows': [for (final row in rows) row.toJson()],
    'preference': preference.toJson(),
    'emptyDay': emptyDay,
    'loadedAt': loadedAt.toUtc().toIso8601String(),
  };
}

String _string(Map<String, Object?> json, String key) {
  final value = json[key];
  if (value is String && value.isNotEmpty) {
    return value;
  }
  throw FormatException('$key is missing.');
}

String? _optionalString(Map<String, Object?> json, String key) {
  final value = json[key];
  return value is String ? value : null;
}

int _int(Map<String, Object?> json, String key) {
  final value = json[key];
  if (value is num && value >= 0) {
    return value.toInt();
  }
  throw FormatException('$key is not a count.');
}

DateTime _time(Map<String, Object?> json, String key) {
  final parsed = _optionalTime(json, key);
  if (parsed == null) {
    throw FormatException('$key is missing.');
  }
  return parsed;
}

DateTime? _optionalTime(Map<String, Object?> json, String key) {
  final raw = json[key];
  if (raw is! String) {
    return null;
  }
  return DateTime.tryParse(raw);
}

List<String> _stringList(Map<String, Object?> json, String key) {
  final raw = json[key];
  if (raw is! List) {
    return const [];
  }
  return [
    for (final value in raw)
      if (value is String) value,
  ];
}

Map<String, Object?> _objectMap(Map<Object?, Object?> value) => {
  for (final entry in value.entries)
    entry.key.toString(): entry.value,
};
