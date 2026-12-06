import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { Alert } from "@/components/primitives/alert";
import { ButtonLink } from "@/components/primitives/button";
import { getSessionApi } from "@/lib/api/server";

import { ActivityHeader } from "./activity-header";
import { ActionLogView } from "./action-log-view";
import { actionLogCopy } from "./copy";
import {
  STATUS_QUERY,
  actionRowFor,
  activityHref,
  parseCategory,
  parseSort,
  parseStatusFilter,
  sortActions,
  type ActionCategory,
  type ActivityStatusFilter,
  type SortOrder,
} from "./format";
import type { components } from "../../../lib/api/schema";

type SearchParams = Promise<Record<string, string | string[] | undefined>>;
type ActionStatus = components["schemas"]["Action_properties-status"];

export const metadata: Metadata = {
  title: actionLogCopy.title,
  description: actionLogCopy.intro,
};

function firstValue(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

function statusQuery(
  filter: ActivityStatusFilter,
): ActionStatus[] | undefined {
  if (filter === "all") return undefined;
  return [...STATUS_QUERY[filter]];
}

interface ActivityQuery {
  limit: number;
  cursor?: string;
  status?: ActionStatus[];
  category?: ActionCategory;
}

/**
 * Screen 15, Action Log. Filters, sort, and the cursor are URL parameters so a filtered log is
 * shareable and the back button restores the previous view (FEAT-008). The action list is the one
 * personal read; the owner profile supplies the locale and zone for the timestamps.
 */
export default async function ActivityPage({
  searchParams,
}: Readonly<{ searchParams: SearchParams }>) {
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const params = await searchParams;
  const statusFilter = parseStatusFilter(firstValue(params.status));
  const category = parseCategory(firstValue(params.category));
  const sort: SortOrder = parseSort(firstValue(params.sort));
  const q = firstValue(params.q)?.trim() ?? "";
  const cursorValue = firstValue(params.cursor);
  const cursor =
    cursorValue !== undefined && cursorValue.trim().length > 0 ? cursorValue.trim() : null;

  const query: ActivityQuery = { limit: 50 };
  if (cursor !== null) query.cursor = cursor;
  const status = statusQuery(statusFilter);
  if (status !== undefined) query.status = status;
  if (category !== null) query.category = category;

  const [user, actions] = await Promise.all([
    api.client.call("getCurrentUser"),
    api.client.call("listActions", { query }),
  ]);

  if (!actions.ok) {
    if (actions.failure.code === "unauthenticated") redirect("/welcome");
    return (
      <div className="flex flex-col gap-8">
        <ActivityHeader
          backHref="/home"
          backLabel={actionLogCopy.back}
          title={actionLogCopy.title}
          intro={actionLogCopy.intro}
        />
        <Alert
          tone="error"
          title={actionLogCopy.errors.title}
          action={
            <ButtonLink
              href={activityHref({ status: statusFilter, category, sort, q })}
              variant="outline"
            >
              {actionLogCopy.errors.retry}
            </ButtonLink>
          }
        >
          {actionLogCopy.errors.body}
        </Alert>
      </div>
    );
  }

  const locale = user.ok ? user.data.locale : "en-US";
  const timeZone = user.ok ? user.data.timeZone : "Etc/UTC";
  const ordered = sortActions(actions.data.items, sort);
  const allRows = ordered.map((action) => actionRowFor(action, locale, timeZone));
  const needle = q.toLocaleLowerCase(locale);
  const rows =
    needle.length === 0
      ? allRows
      : allRows.filter((row) =>
          `${row.description} ${row.categoryLabel} ${row.statusLabel} ${row.serviceLabel}`
            .toLocaleLowerCase(locale)
            .includes(needle),
        );
  const latest = rows[0] ?? null;
  const rest = rows.slice(1);
  const filtered = statusFilter !== "all" || category !== null || cursor !== null || q.length > 0;

  return (
    <ActionLogView
      latest={latest}
      rows={rest}
      statusFilter={statusFilter}
      category={category}
      sort={sort}
      q={q}
      cursor={cursor}
      nextCursor={actions.data.nextCursor}
      loadError={false}
      empty={rows.length === 0 && !filtered}
      noMatch={rows.length === 0 && filtered}
    />
  );
}
