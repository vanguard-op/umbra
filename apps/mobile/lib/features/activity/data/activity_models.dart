/// Activity Log selection rules and the filters Screen 15 declares
/// (FEAT-008, Screen 15).
///
/// Screens 15 and 16 read the C-001 revision 11 `Action` entity: the base
/// [ActionEntity] Home shares plus the category parameters, durable versions,
/// and Stripe authentication state revision 11 added. [ActivityAction] keeps
/// those three projections together so the log can mark an edited row and the
/// detail can render the plan the owner actually approved.
library;

import '../../../core/api/api_client.dart';
import '../../home/data/home_models.dart';

/// The status tabs Screen 15 shows. Failed covers failed and cancelled so the
/// tab matches FEAT-008's acceptance criterion.
enum ActionStatusFilter { all, pending, executed, failed, undone }

extension ActionStatusFilterRules on ActionStatusFilter {
  /// The contract statuses this tab asks the API for.
  List<String> get statuses => switch (this) {
    ActionStatusFilter.all => const [],
    // Authenticating is still an owner-facing pending state (FEAT-006).
    ActionStatusFilter.pending => const [
      'proposed',
      'approved',
      'authenticating',
    ],
    ActionStatusFilter.executed => const ['executed'],
    ActionStatusFilter.failed => const ['failed', 'cancelled'],
    ActionStatusFilter.undone => const ['undone'],
  };

  bool get isActive => this != ActionStatusFilter.all;

  /// The Screen 15 query value that persists this filter, or null for All.
  String? get queryValue => switch (this) {
    ActionStatusFilter.all => null,
    ActionStatusFilter.pending => 'pending',
    ActionStatusFilter.executed => 'executed',
    ActionStatusFilter.failed => 'failed',
    ActionStatusFilter.undone => 'undone',
  };

  bool matches(ActivityAction action) {
    if (this == ActionStatusFilter.all) {
      return true;
    }
    return statuses.contains(action.action.status);
  }
}

/// The action categories Screen 15 filters by.
enum ActionCategoryFilter { all, messaging, scheduling, purchase, dataShare }

extension ActionCategoryFilterRules on ActionCategoryFilter {
  String? get value => switch (this) {
    ActionCategoryFilter.all => null,
    ActionCategoryFilter.messaging => 'messaging',
    ActionCategoryFilter.scheduling => 'scheduling',
    ActionCategoryFilter.purchase => 'purchase',
    ActionCategoryFilter.dataShare => 'data_share',
  };

  bool matches(ActivityAction action) =>
      value == null || action.action.category == value;
}

/// The status a Screen 15 location names; an unknown value reads as All.
ActionStatusFilter _statusFromQuery(String? value) {
  return switch (value) {
    'pending' => ActionStatusFilter.pending,
    'executed' => ActionStatusFilter.executed,
    'failed' => ActionStatusFilter.failed,
    'undone' => ActionStatusFilter.undone,
    _ => ActionStatusFilter.all,
  };
}

/// The category a Screen 15 location names; an unknown value reads as All.
ActionCategoryFilter _categoryFromQuery(String? value) {
  return switch (value) {
    'messaging' => ActionCategoryFilter.messaging,
    'scheduling' => ActionCategoryFilter.scheduling,
    'purchase' => ActionCategoryFilter.purchase,
    'data_share' => ActionCategoryFilter.dataShare,
    _ => ActionCategoryFilter.all,
  };
}

/// The date presets Screen 15 offers beside the custom range (Screen 15 Date
/// range filter, FEAT-008).
enum ActionDatePreset { allTime, today, last7Days, last30Days, custom }

/// One applied date window over the action's creation time.
///
/// The start is the first microsecond of the local day and the end is the last
/// microsecond of the local end day, so both ends match C-001's inclusive
/// `from` and `to` bounds. The presets count calendar days around "now", which
/// keeps "Today" and "Last 7 days" stable across a daylight-saving change.
final class ActionDateRange {
  const ActionDateRange._({required this.preset, this.start, this.end});

  /// The default: every action, with no bounds on the request.
  const ActionDateRange.allTime() : this._(preset: ActionDatePreset.allTime);

  /// Since the owner's local midnight.
  factory ActionDateRange.today(DateTime now) {
    final local = now.toLocal();
    return ActionDateRange._(
      preset: ActionDatePreset.today,
      start: _startOfDay(local),
      end: _endOfDay(local),
    );
  }

  /// The seven calendar days ending today, today included.
  factory ActionDateRange.last7Days(DateTime now) {
    final local = now.toLocal();
    return ActionDateRange._(
      preset: ActionDatePreset.last7Days,
      start: _startOfDay(_daysBefore(local, 6)),
      end: _endOfDay(local),
    );
  }

  /// The thirty calendar days ending today, today included.
  factory ActionDateRange.last30Days(DateTime now) {
    final local = now.toLocal();
    return ActionDateRange._(
      preset: ActionDatePreset.last30Days,
      start: _startOfDay(_daysBefore(local, 29)),
      end: _endOfDay(local),
    );
  }

  /// The owner's chosen start and end dates, both days included.
  ///
  /// A reversed pair is swapped rather than discarded, so a picker that returns
  /// the two dates out of order still applies the days the owner selected.
  factory ActionDateRange.custom(DateTime start, DateTime end) {
    final first = _startOfDay(start);
    final last = _endOfDay(end);
    if (last.isBefore(first)) {
      return ActionDateRange._(
        preset: ActionDatePreset.custom,
        start: _startOfDay(end),
        end: _endOfDay(start),
      );
    }
    return ActionDateRange._(
      preset: ActionDatePreset.custom,
      start: first,
      end: last,
    );
  }

  /// Reads the range back from a Screen 15 location's query parameters.
  ///
  /// An absent or unrecognized value is All time, so a hand-edited or stale
  /// link never hides the log behind a range the client cannot resolve.
  factory ActionDateRange.fromQuery(
    Map<String, String?> query, {
    required DateTime now,
  }) {
    final start = DateTime.tryParse(query['start'] ?? '');
    final end = DateTime.tryParse(query['end'] ?? '');
    return switch (query['range']) {
      'today' => ActionDateRange.today(now),
      '7d' => ActionDateRange.last7Days(now),
      '30d' => ActionDateRange.last30Days(now),
      'custom' when start != null && end != null => ActionDateRange.custom(
        start,
        end,
      ),
      _ => const ActionDateRange.allTime(),
    };
  }

  final ActionDatePreset preset;

  /// The inclusive local start of the window; null for All time.
  final DateTime? start;

  /// The inclusive local end of the window; null for All time.
  final DateTime? end;

  bool get isActive => preset != ActionDatePreset.allTime;

  /// The C-001 `from` bound, or null when the range is All time.
  DateTime? get from => start;

  /// The C-001 `to` bound, or null when the range is All time.
  DateTime? get to => end;

  /// Whether the action was created inside the window (both ends included).
  bool matches(ActivityAction action) {
    final start = this.start;
    final end = this.end;
    if (start == null || end == null) {
      return true;
    }
    final created = action.action.createdAt;
    return !created.isBefore(start) && !created.isAfter(end);
  }

  /// The Screen 15 query parameters that persist this range in the location.
  ///
  /// All time emits nothing so the default log link stays clean.
  Map<String, String> toQuery() {
    return switch (preset) {
      ActionDatePreset.allTime => const {},
      ActionDatePreset.today => const {'range': 'today'},
      ActionDatePreset.last7Days => const {'range': '7d'},
      ActionDatePreset.last30Days => const {'range': '30d'},
      ActionDatePreset.custom => {
        'range': 'custom',
        'start': _dateKey(start!),
        'end': _dateKey(end!),
      },
    };
  }

  static DateTime _startOfDay(DateTime day) =>
      DateTime(day.year, day.month, day.day);

  /// The next local midnight minus one microsecond, so a daylight-saving
  /// change inside the day never trims or spills the window.
  static DateTime _endOfDay(DateTime day) => DateTime(
    day.year,
    day.month,
    day.day + 1,
  ).subtract(const Duration(microseconds: 1));

  /// A local calendar day offset that stays on the same wall-clock day across a
  /// daylight-saving change.
  static DateTime _daysBefore(DateTime day, int days) =>
      DateTime(day.year, day.month, day.day - days);

  static String _dateKey(DateTime day) {
    final month = day.month.toString().padLeft(2, '0');
    final date = day.day.toString().padLeft(2, '0');
    return '${day.year}-$month-$date';
  }

  @override
  bool operator ==(Object other) {
    return other is ActionDateRange &&
        other.preset == preset &&
        other.start == start &&
        other.end == end;
  }

  @override
  int get hashCode => Object.hash(preset, start, end);
}

/// The three Screen 15 filters as one selection (FEAT-008, Screen 15).
///
/// The selection is both the family key for the log read and the shape the
/// location's query carries, so a reload, a filtered link, and a return from
/// Action Detail restore the same filtered log.
final class ActionFilterSelection {
  const ActionFilterSelection({
    required this.status,
    required this.category,
    required this.dateRange,
  });

  /// The unfiltered log.
  const ActionFilterSelection.all()
    : status = ActionStatusFilter.all,
      category = ActionCategoryFilter.all,
      dateRange = const ActionDateRange.allTime();

  /// Reads the three filters back from a Screen 15 location's query.
  ///
  /// An absent or unrecognized value reads as All, so a stale or hand-edited
  /// link never hides the log behind a filter the client cannot resolve.
  factory ActionFilterSelection.fromQuery(
    Map<String, String?> query, {
    required DateTime now,
  }) {
    return ActionFilterSelection(
      status: _statusFromQuery(query['status']),
      category: _categoryFromQuery(query['category']),
      dateRange: ActionDateRange.fromQuery(query, now: now),
    );
  }

  final ActionStatusFilter status;
  final ActionCategoryFilter category;
  final ActionDateRange dateRange;

  bool get isActive =>
      status.isActive ||
      category != ActionCategoryFilter.all ||
      dateRange.isActive;

  /// How many of the three filters narrow the log; the Filters pill shows it.
  int get appliedCount =>
      (status.isActive ? 1 : 0) +
      (category != ActionCategoryFilter.all ? 1 : 0) +
      (dateRange.isActive ? 1 : 0);

  ActionFilterSelection copyWith({
    ActionStatusFilter? status,
    ActionCategoryFilter? category,
    ActionDateRange? dateRange,
  }) {
    return ActionFilterSelection(
      status: status ?? this.status,
      category: category ?? this.category,
      dateRange: dateRange ?? this.dateRange,
    );
  }

  /// The Screen 15 query parameters that persist this selection in the
  /// location. An unfiltered selection emits nothing.
  Map<String, String> toQuery() => {
    if (status.queryValue != null) 'status': status.queryValue!,
    if (category.value != null) 'category': category.value!,
    ...dateRange.toQuery(),
  };

  @override
  bool operator ==(Object other) {
    return other is ActionFilterSelection &&
        other.status == status &&
        other.category == category &&
        other.dateRange == dateRange;
  }

  @override
  int get hashCode => Object.hash(status, category, dateRange);
}

/// Applies the selected status, category, and date range to a page of actions.
///
/// Offline reads and merged status requests have already been filtered by the
/// server where possible; this local pass keeps the cached list honest and
/// powers the search field.
List<ActivityAction> filterActions(
  Iterable<ActivityAction> actions, {
  required ActionStatusFilter status,
  required ActionCategoryFilter category,
  ActionDateRange dateRange = const ActionDateRange.allTime(),
}) {
  return [
    for (final action in actions)
      if (status.matches(action) &&
          category.matches(action) &&
          dateRange.matches(action))
        action,
  ];
}

/// Newest activity first. The contract returns newest first already; sorting
/// again keeps merged status requests in the same order.
List<ActivityAction> newestFirst(Iterable<ActivityAction> actions) {
  final ordered = [...actions];
  ordered.sort((first, second) {
    final firstAt = first.action.executedAt ?? first.action.createdAt;
    final secondAt = second.action.executedAt ?? second.action.createdAt;
    return secondAt.compareTo(firstAt);
  });
  return ordered;
}

/// One category payload as C-001 revision 11 carries it (FEAT-006).
///
/// A plan missing a required field for its category is already rejected by the
/// executor; the client still decodes strictly so a malformed projection never
/// reaches a widget as a half-filled plan.
sealed class ActionParameters {
  const ActionParameters();

  /// Decodes the payload the action's [category] selects.
  static ActionParameters fromJson(String category, Map<String, Object?> json) {
    return switch (category) {
      'messaging' => MessagingParameters.fromJson(json),
      'scheduling' => SchedulingParameters.fromJson(json),
      'purchase' => PurchaseParameters.fromJson(json),
      'data_share' => DataShareParameters.fromJson(json),
      _ => throw FormatException('Unknown action category "$category".'),
    };
  }

  Map<String, Object?> toJson();
}

/// The recipient, subject, and body a messaging action sends (FEAT-006).
final class MessagingParameters extends ActionParameters {
  const MessagingParameters({
    required this.recipient,
    required this.subject,
    required this.body,
  });

  factory MessagingParameters.fromJson(Map<String, Object?> json) {
    return MessagingParameters(
      recipient: _parameterString(json, 'recipient'),
      subject: _parameterString(json, 'subject'),
      body: _parameterString(json, 'body'),
    );
  }

  final String recipient;
  final String subject;
  final String body;

  @override
  Map<String, Object?> toJson() => {
    'recipient': recipient,
    'subject': subject,
    'body': body,
  };
}

/// The event a scheduling action creates (FEAT-006).
final class SchedulingParameters extends ActionParameters {
  const SchedulingParameters({
    required this.title,
    required this.startsAt,
    required this.endsAt,
    required this.participants,
    this.location,
  });

  factory SchedulingParameters.fromJson(Map<String, Object?> json) {
    final location = json['location'];
    return SchedulingParameters(
      title: _parameterString(json, 'title'),
      startsAt: _parameterTime(json, 'startsAt'),
      endsAt: _parameterTime(json, 'endsAt'),
      participants: _parameterStrings(json, 'participants'),
      location: location is String && location.isNotEmpty ? location : null,
    );
  }

  final String title;
  final DateTime startsAt;
  final DateTime endsAt;
  final List<String> participants;
  final String? location;

  @override
  Map<String, Object?> toJson() => {
    'title': title,
    'startsAt': startsAt.toUtc().toIso8601String(),
    'endsAt': endsAt.toUtc().toIso8601String(),
    'participants': participants,
    if (location != null) 'location': location,
  };
}

/// The merchant, amount, and currency a Stripe purchase charges (FEAT-006).
final class PurchaseParameters extends ActionParameters {
  const PurchaseParameters({
    required this.merchant,
    required this.amountCents,
    required this.currency,
  });

  factory PurchaseParameters.fromJson(Map<String, Object?> json) {
    return PurchaseParameters(
      merchant: _parameterString(json, 'merchant'),
      amountCents: _parameterInt(json, 'amountCents'),
      currency: _parameterString(json, 'currency'),
    );
  }

  final String merchant;
  final int amountCents;
  final String currency;

  @override
  Map<String, Object?> toJson() => {
    'merchant': merchant,
    'amountCents': amountCents,
    'currency': currency,
  };
}

/// The recipient, shared data, and purpose of a data share (FEAT-006).
final class DataShareParameters extends ActionParameters {
  const DataShareParameters({
    required this.recipient,
    required this.dataDescription,
    required this.purpose,
  });

  factory DataShareParameters.fromJson(Map<String, Object?> json) {
    return DataShareParameters(
      recipient: _parameterString(json, 'recipient'),
      dataDescription: _parameterString(json, 'dataDescription'),
      purpose: _parameterString(json, 'purpose'),
    );
  }

  final String recipient;
  final String dataDescription;
  final String purpose;

  @override
  Map<String, Object?> toJson() => {
    'recipient': recipient,
    'dataDescription': dataDescription,
    'purpose': purpose,
  };
}

/// One immutable plan snapshot in an action's durable history (C-001
/// ActionVersion, FEAT-008).
final class ActionVersion {
  const ActionVersion({
    required this.versionNumber,
    required this.source,
    required this.description,
    required this.parameters,
    required this.costCents,
    required this.createdAt,
  });

  factory ActionVersion.fromJson(
    Map<String, Object?> json, {
    required String category,
  }) {
    final source = _parameterString(json, 'source');
    if (source != 'proposed' && source != 'approved') {
      throw FormatException('Unknown action version source "$source".');
    }
    return ActionVersion(
      versionNumber: _parameterInt(json, 'versionNumber'),
      source: source,
      description: _parameterString(json, 'description'),
      parameters: ActionParameters.fromJson(
        category,
        asObjectMap(json['parameters']),
      ),
      costCents: _parameterInt(json, 'costCents'),
      createdAt: _parameterTime(json, 'createdAt'),
    );
  }

  /// 1 for the proposed version, 2 for the approved version.
  final int versionNumber;

  /// `proposed` or `approved`.
  final String source;
  final String description;
  final ActionParameters parameters;
  final int costCents;
  final DateTime createdAt;

  Map<String, Object?> toJson() => {
    'versionNumber': versionNumber,
    'source': source,
    'description': description,
    'parameters': parameters.toJson(),
    'costCents': costCents,
    'createdAt': createdAt.toUtc().toIso8601String(),
  };
}

/// One action with the revision 11 projections Screens 15 and 16 render
/// (C-001 Action, FEAT-006, FEAT-008).
///
/// The home slice carries the shared lifecycle fields; this record adds the
/// category payload, the durable versions, and the untouched response map so
/// the offline cache round-trips the full contract entity.
final class ActivityAction {
  const ActivityAction({
    required this.action,
    required this.parameters,
    required this.versions,
    required this.json,
    this.failureReason,
  });

  factory ActivityAction.fromJson(Map<String, Object?> json) {
    final action = ActionEntity.fromJson(json);
    final rawParameters = json['parameters'];
    final parameters = rawParameters == null
        ? null
        : ActionParameters.fromJson(
            action.category,
            asObjectMap(rawParameters),
          );
    final rawVersions = json['versions'];
    final versions = <ActionVersion>[];
    if (rawVersions != null) {
      if (rawVersions is! List) {
        throw const FormatException('versions is not a list.');
      }
      for (final raw in rawVersions) {
        versions.add(
          ActionVersion.fromJson(asObjectMap(raw), category: action.category),
        );
      }
    }
    final rawReason = json['failureReason'];
    return ActivityAction(
      action: action,
      parameters: parameters,
      versions: versions,
      json: json,
      failureReason: rawReason is String && rawReason.isNotEmpty
          ? rawReason
          : null,
    );
  }

  final ActionEntity action;

  /// The category payload; absent only when a read projected the bare action.
  final ActionParameters? parameters;

  /// The proposed version always; a second approved version after an edit.
  final List<ActionVersion> versions;

  /// The response map, kept whole so a cache write loses no projection.
  final Map<String, Object?> json;

  /// The owner-facing reason a failed action carries (Action.failureReason,
  /// settled after C-001 revision 11; null until the wire projects it).
  final String? failureReason;

  /// The owner changed a parameter before approving (Screen 15 Edited row,
  /// FEAT-008).
  bool get isEdited => versions.length > 1;

  /// Swaps in a newer entity from a status-changing response while keeping the
  /// parameter and version projections.
  ActivityAction withAction(ActionEntity updated) {
    return ActivityAction(
      action: updated,
      parameters: parameters,
      versions: versions,
      json: {...json, ...updated.toJson()},
      failureReason: failureReason,
    );
  }

  Map<String, Object?> toJson() => json;
}

/// A cursor page of activity records (C-001 ActionPage, Screen 15).
final class ActivityActionPage {
  const ActivityActionPage({required this.items, this.nextCursor});

  final List<ActivityAction> items;
  final String? nextCursor;

  factory ActivityActionPage.fromJson(Map<String, Object?> json) {
    final items = json['items'];
    if (items is! List) {
      throw const FormatException('items is not a list.');
    }
    final nextCursor = json['nextCursor'];
    return ActivityActionPage(
      items: [
        for (final item in items) ActivityAction.fromJson(asObjectMap(item)),
      ],
      nextCursor: nextCursor is String ? nextCursor : null,
    );
  }

  Map<String, Object?> toJson() => {
    'items': [for (final action in items) action.toJson()],
    'nextCursor': nextCursor,
  };
}

/// The Stripe-hosted authentication handoff (C-001 ActionAuthentication).
///
/// The URL is a capability secret: it is opened in the system browser and never
/// logged, cached, or shown as a reference (NFR-039, NFR-040).
final class ActionAuthentication {
  const ActionAuthentication({
    required this.authenticationUrl,
    required this.expiresAt,
  });

  factory ActionAuthentication.fromJson(Map<String, Object?> json) {
    return ActionAuthentication(
      authenticationUrl: _parameterString(json, 'authenticationUrl'),
      expiresAt: _parameterTime(json, 'expiresAt'),
    );
  }

  final String authenticationUrl;
  final DateTime expiresAt;
}

String _parameterString(Map<String, Object?> json, String key) {
  final value = json[key];
  if (value is! String || value.isEmpty) {
    throw FormatException('$key is required and must be a non-empty string.');
  }
  return value;
}

int _parameterInt(Map<String, Object?> json, String key) {
  final value = json[key];
  if (value is! num) {
    throw FormatException('$key is required and must be a number.');
  }
  return value.toInt();
}

DateTime _parameterTime(Map<String, Object?> json, String key) {
  final raw = _parameterString(json, key);
  final parsed = DateTime.tryParse(raw);
  if (parsed == null) {
    throw FormatException('$key is not a valid date-time.');
  }
  return parsed;
}

List<String> _parameterStrings(Map<String, Object?> json, String key) {
  final value = json[key];
  if (value is! List || value.isEmpty) {
    throw FormatException('$key is required and must be a non-empty list.');
  }
  return [
    for (final item in value)
      if (item is String && item.isNotEmpty)
        item
      else
        throw FormatException('$key must contain non-empty strings.'),
  ];
}
