/// Activity Log selection rules and the filters Screen 15 declares
/// (FEAT-008, Screen 15).
///
/// The list reads the contract `Action` entity defined with the Home slice, so
/// both screens decode the same shape; these helpers keep the status tabs and
/// the client-side filter out of the widgets.
library;

import '../../home/data/home_models.dart';

/// The status tabs Screen 15 shows. Failed covers failed and cancelled so the
/// tab matches FEAT-008's acceptance criterion.
enum ActionStatusFilter { all, pending, executed, failed, undone }

extension ActionStatusFilterRules on ActionStatusFilter {
  /// The contract statuses this tab asks the API for.
  List<String> get statuses => switch (this) {
    ActionStatusFilter.all => const [],
    ActionStatusFilter.pending => const ['proposed', 'approved'],
    ActionStatusFilter.executed => const ['executed'],
    ActionStatusFilter.failed => const ['failed', 'cancelled'],
    ActionStatusFilter.undone => const ['undone'],
  };

  bool get isActive => this != ActionStatusFilter.all;

  bool matches(ActionEntity action) {
    if (this == ActionStatusFilter.all) {
      return true;
    }
    return statuses.contains(action.status);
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

  bool matches(ActionEntity action) =>
      value == null || action.category == value;
}

/// Applies the selected status and category to a page of actions.
///
/// Offline reads and merged status requests have already been filtered by the
/// server where possible; this local pass keeps the cached list honest and
/// powers the search field.
List<ActionEntity> filterActions(
  Iterable<ActionEntity> actions, {
  required ActionStatusFilter status,
  required ActionCategoryFilter category,
}) {
  return [
    for (final action in actions)
      if (status.matches(action) && category.matches(action)) action,
  ];
}

/// Newest activity first. The contract returns newest first already; sorting
/// again keeps merged status requests in the same order.
List<ActionEntity> newestFirst(Iterable<ActionEntity> actions) {
  final ordered = [...actions];
  ordered.sort((first, second) {
    final firstAt = first.executedAt ?? first.createdAt;
    final secondAt = second.executedAt ?? second.createdAt;
    return secondAt.compareTo(firstAt);
  });
  return ordered;
}
