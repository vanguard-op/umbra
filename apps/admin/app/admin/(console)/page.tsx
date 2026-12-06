import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { QueueError } from "../../../components/queue/queue-error";
import { QueueFilters } from "../../../components/queue/queue-filters";
import type { QueueFiltersState } from "../../../components/queue/params";
import {
  parseFilters,
  queueHref,
} from "../../../components/queue/params";
import { QueueView } from "../../../components/queue/queue-view";
import {
  getAdminMetrics,
  listAdminReports,
} from "../../../lib/server/admin-api";
import { adminSignInPathFor } from "../../../lib/server/return-path";
import { readUsableAdminSession } from "../../../lib/server/session";
import { currentStaff } from "./_data/staff";

export const metadata: Metadata = {
  title: "Cases · Umbra",
  description: "The Umbra Trust and Safety case queue.",
};

type SearchParams = Promise<Record<string, string | string[] | undefined>>;

function firstValue(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

/** Screen 20: the case queue, with filters, sort, and cursor in the URL. */
export default async function DashboardPage({
  searchParams,
}: Readonly<{ searchParams: SearchParams }>) {
  const staff = await currentStaff();
  if (staff === null) redirect(adminSignInPathFor("/admin", ""));

  const params = await searchParams;
  const filters: QueueFiltersState = parseFilters(params);
  const cursor = firstValue(params.cursor);
  const retryHref = queueHref(filters, cursor);

  const session = await readUsableAdminSession();
  if (session === null) redirect(adminSignInPathFor(retryHref, "", true));

  const [queue, metrics] = await Promise.all([
    listAdminReports(session.accessToken, {
      status: filters.status === "all" ? undefined : filters.status,
      category: filters.category === "all" ? undefined : filters.category,
      cursor,
      limit: 25,
    }),
    getAdminMetrics(session.accessToken),
  ]);

  if (!queue.ok) {
    if (queue.failure.code === "unauthenticated") {
      redirect(adminSignInPathFor(retryHref, "", true));
    }
    return (
      <div className="mx-auto w-full max-w-6xl px-4 py-6 tablet:px-6 desktop:px-8">
        <header className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-caption uppercase tracking-wide text-text-secondary">
              Case desk
            </p>
            <h1 className="mt-1 font-display text-display-2 text-text-primary">
              Cases
            </h1>
          </div>
        </header>
        <div className="mt-4">
          <QueueFilters filters={filters} />
        </div>
        <QueueError code={queue.failure.code} retryHref={retryHref} />
      </div>
    );
  }

  const now = new Date();
  const metricsData = metrics.ok ? metrics.data : null;

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-6 tablet:px-6 desktop:px-8">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-caption uppercase tracking-wide text-text-secondary">
            Case desk
          </p>
          <h1 className="mt-1 font-display text-display-2 text-text-primary">Cases</h1>
          <p className="mt-2 max-w-prose text-body text-text-secondary">
            {filters.sort === "newest"
              ? "Newest cases first, with the oldest high-priority case held at the top."
              : "Oldest cases first, with the oldest high-priority case held at the top."}
          </p>
        </div>
        <p className="font-mono text-caption text-text-secondary">
          {queue.data.items.length}{" "}
          {queue.data.items.length === 1 ? "case" : "cases"} on this page
        </p>
      </header>

      <div className="mt-4">
        <QueueFilters filters={filters} />
      </div>

      <QueueView
        reports={queue.data.items}
        metrics={metricsData}
        filters={filters}
        nextCursor={queue.data.nextCursor}
        now={now}
        returnHref={retryHref}
      />
    </div>
  );
}
