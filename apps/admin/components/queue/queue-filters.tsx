"use client";

import { useRouter } from "next/navigation";

import { reportCategoryLabel, reportStatusLabel } from "../../lib/format";
import type { QueueFiltersState, PriorityFilter } from "./params";
import { queueHref, REPORT_CATEGORIES, REPORT_STATUSES } from "./params";
import { cx } from "../../lib/cn";
import { SelectField, type SelectOption } from "../ui/field";

const PRIORITIES: ReadonlyArray<{ value: PriorityFilter; label: string }> = [
  { value: "all", label: "All priorities" },
  { value: "high", label: "High" },
  { value: "medium", label: "Medium" },
  { value: "low", label: "Low" },
];

const STATUS_OPTIONS: readonly SelectOption[] = [
  { value: "all", label: "All statuses" },
  ...REPORT_STATUSES.map((status) => ({
    value: status,
    label: reportStatusLabel(status),
  })),
];

const CATEGORY_OPTIONS: readonly SelectOption[] = [
  { value: "all", label: "All categories" },
  ...REPORT_CATEGORIES.map((category) => ({
    value: category,
    label: reportCategoryLabel(category),
  })),
];

const SORT_OPTIONS: readonly SelectOption[] = [
  { value: "oldest", label: "Oldest first" },
  { value: "newest", label: "Newest first" },
];

export interface QueueFiltersProps {
  filters: QueueFiltersState;
}

/**
 * Filters write to the URL so a queue view reproduces from a link. The server
 * reads the same params and applies them before rendering.
 */
export function QueueFilters({ filters }: QueueFiltersProps) {
  const router = useRouter();

  function apply(next: Partial<QueueFiltersState>): void {
    router.push(queueHref({ ...filters, ...next }, null));
  }

  return (
    <div className="flex flex-col gap-3 border-y border-border bg-surface py-4">
      <div
        role="group"
        aria-label="Priority filter"
        className="flex flex-wrap gap-1"
      >
        {PRIORITIES.map((priority) => {
          const active = filters.priority === priority.value;
          return (
            <button
              key={priority.value}
              type="button"
              aria-pressed={active}
              onClick={() => apply({ priority: priority.value })}
              className={cx(
                "min-h-button-height rounded-sm border px-3 py-2 text-label motion-safe:transition-colors",
                active
                  ? "border-dusk-300 bg-dusk-100 text-dusk-700"
                  : "border-transparent text-text-secondary hover:bg-surface-secondary hover:text-text-primary",
              )}
            >
              {priority.label}
            </button>
          );
        })}
      </div>

      <div className="grid gap-3 tablet:grid-cols-3">
        <SelectField
          id="queue-status"
          label="Status"
          value={filters.status}
          options={STATUS_OPTIONS}
          onChange={(event) => apply({ status: event.target.value as QueueFiltersState["status"] })}
        />
        <SelectField
          id="queue-category"
          label="Category"
          value={filters.category}
          options={CATEGORY_OPTIONS}
          onChange={(event) =>
            apply({ category: event.target.value as QueueFiltersState["category"] })
          }
        />
        <SelectField
          id="queue-sort"
          label="Sort"
          value={filters.sort}
          options={SORT_OPTIONS}
          onChange={(event) => apply({ sort: event.target.value as QueueFiltersState["sort"] })}
        />
      </div>
    </div>
  );
}
