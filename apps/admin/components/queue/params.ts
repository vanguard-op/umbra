import type {
  ReportCategory,
  ReportStatus,
} from "../../lib/server/admin-api";

export const REPORT_STATUSES: readonly ReportStatus[] = [
  "open",
  "triaged",
  "resolved",
  "dismissed",
];

export const REPORT_CATEGORIES: readonly ReportCategory[] = [
  "harassment",
  "impersonation",
  "sexual",
  "self_harm",
  "spam",
  "privacy",
  "safety",
];

export type QueueSort = "oldest" | "newest";
export type PriorityFilter = "all" | "high" | "medium" | "low";

export interface QueueFiltersState {
  status: ReportStatus | "all";
  category: ReportCategory | "all";
  priority: PriorityFilter;
  sort: QueueSort;
}

export const DEFAULT_FILTERS: QueueFiltersState = {
  status: "all",
  category: "all",
  priority: "all",
  sort: "oldest",
};

type RawSearchParams = Record<string, string | string[] | undefined>;

function firstValue(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

function isStatus(value: string): value is ReportStatus {
  return (REPORT_STATUSES as readonly string[]).includes(value);
}

function isCategory(value: string): value is ReportCategory {
  return (REPORT_CATEGORIES as readonly string[]).includes(value);
}

function isPriority(value: string): value is PriorityFilter {
  return value === "all" || value === "high" || value === "medium" || value === "low";
}

function isSort(value: string): value is QueueSort {
  return value === "oldest" || value === "newest";
}

export function parseFilters(params: RawSearchParams): QueueFiltersState {
  const status = firstValue(params.status);
  const category = firstValue(params.category);
  const priority = firstValue(params.priority);
  const sort = firstValue(params.sort);
  return {
    status: status !== undefined && isStatus(status) ? status : "all",
    category: category !== undefined && isCategory(category) ? category : "all",
    priority: priority !== undefined && isPriority(priority) ? priority : "all",
    sort: sort !== undefined && isSort(sort) ? sort : "oldest",
  };
}

export function hasFilters(filters: QueueFiltersState): boolean {
  return (
    filters.status !== "all" ||
    filters.category !== "all" ||
    filters.priority !== "all"
  );
}

export function filtersToQuery(
  filters: QueueFiltersState,
  cursor?: string | null,
): string {
  const search = new URLSearchParams();
  if (filters.status !== "all") search.set("status", filters.status);
  if (filters.category !== "all") search.set("category", filters.category);
  if (filters.priority !== "all") search.set("priority", filters.priority);
  if (filters.sort !== "oldest") search.set("sort", filters.sort);
  if (cursor !== undefined && cursor !== null && cursor.length > 0) {
    search.set("cursor", cursor);
  }
  return search.toString();
}

export function queueHref(
  filters: QueueFiltersState,
  cursor?: string | null,
): string {
  const query = filtersToQuery(filters, cursor);
  return query.length === 0 ? "/admin" : `/admin?${query}`;
}
