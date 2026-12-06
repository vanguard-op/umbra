import type { AuditEvent } from "../../lib/server/admin-api";
import { formatUtc } from "../../lib/format";
import { Badge } from "../ui/badge";
import { ButtonLink } from "../ui/button";
import { EmptyState } from "../ui/empty-state";
import { Icon } from "../ui/icon";
import type { AuditExportAction } from "./actions";
import { ExportControl } from "./export-control";
import {
  actionLabel,
  actorRoleLabel,
  isEnforcementEvent,
  targetTypeLabel,
} from "./labels";
import type { AuditFiltersState } from "./params";
import { auditHref, hasAuditFilters } from "./params";

function targetHref(event: AuditEvent): string | null {
  // Only a report target has a declared screen. Other target classes are shown
  // as their identifier rather than linking to a route the console does not own.
  if (event.targetType !== "report") return null;
  return `/admin/reports/${encodeURIComponent(event.targetId)}`;
}

function EventMeta({ event }: Readonly<{ event: AuditEvent }>) {
  return (
    <dl className="flex flex-wrap gap-x-4 gap-y-1 text-caption text-text-secondary">
      <div className="flex gap-1">
        <dt>Actor</dt>
        <dd className="text-text-primary">{actorRoleLabel(event.actorRole)}</dd>
      </div>
      <div className="flex min-w-0 gap-1">
        <dt>Target</dt>
        <dd className="break-all font-mono text-text-primary">{event.targetId}</dd>
      </div>
      <div className="flex gap-1">
        <dt>Time</dt>
        <dd className="font-mono text-text-primary">
          <time dateTime={event.createdAt}>{formatUtc(event.createdAt)}</time>
        </dd>
      </div>
      <div className="flex min-w-0 gap-1">
        <dt>Entry</dt>
        <dd className="break-all font-mono text-text-primary">{event.id}</dd>
      </div>
    </dl>
  );
}

function LeadEvent({
  event,
  href,
}: Readonly<{ event: AuditEvent; href: string | null }>) {
  return (
    <section
      aria-labelledby="audit-lead"
      className="border-y border-l-2 border-border border-l-dusk-700 bg-surface-secondary py-5 pl-4 pr-4 dark:border-l-dusk-500 tablet:pl-5"
    >
      <p className="font-mono text-caption uppercase tracking-wide text-text-secondary">
        {isEnforcementEvent(event.actorRole)
          ? "Most recent enforcement action"
          : "Most recent entry"}
      </p>
      <div className="mt-2 flex flex-wrap items-center gap-2">
        <h2
          id="audit-lead"
          className="font-display text-display-2 text-text-primary"
        >
          {actionLabel(event.action)}
        </h2>
        <Badge tone="accent">{targetTypeLabel(event.targetType)}</Badge>
        <Badge tone="neutral">{actorRoleLabel(event.actorRole)}</Badge>
      </div>
      <blockquote className="mt-3 max-w-prose whitespace-pre-wrap break-words font-display text-heading-1 text-text-primary">
        {event.reason}
      </blockquote>
      <div className="mt-4">
        <EventMeta event={event} />
      </div>
      {href !== null ? (
        <div className="mt-4">
          <ButtonLink variant="outline" href={href}>
            Open report
            <Icon name="arrow-right" size="sm" />
          </ButtonLink>
        </div>
      ) : null}
    </section>
  );
}

function EventRow({ event }: Readonly<{ event: AuditEvent }>) {
  const href = targetHref(event);
  const body = (
    <>
      <time
        className="font-mono text-caption text-text-secondary desktop:col-span-3"
        dateTime={event.createdAt}
      >
        {formatUtc(event.createdAt)}
      </time>
      <div className="min-w-0 desktop:col-span-9">
        <div className="flex flex-wrap items-baseline gap-x-3 gap-y-2">
          <span className="text-body text-text-primary">{actionLabel(event.action)}</span>
          <Badge tone="neutral">{targetTypeLabel(event.targetType)}</Badge>
          <span className="break-all font-mono text-caption text-text-secondary">
            {event.targetId}
          </span>
        </div>
        <p className="mt-1 max-w-prose text-caption text-text-secondary">
          {event.reason}
        </p>
        <p className="mt-1 flex flex-wrap gap-x-2 gap-y-1 text-caption text-text-secondary">
          <span>{actorRoleLabel(event.actorRole)}</span>
          <span aria-hidden="true">·</span>
          <span className="break-all font-mono">{event.id}</span>
        </p>
      </div>
    </>
  );

  if (href === null) {
    return (
      <li>
        <div className="flex flex-wrap items-baseline gap-x-3 gap-y-2 border-b border-border py-4 desktop:grid desktop:grid-cols-12 desktop:gap-4">
          {body}
        </div>
      </li>
    );
  }

  return (
    <li>
      <a
        href={href}
        className="flex flex-wrap items-baseline gap-x-3 gap-y-2 border-b border-border py-4 hover:bg-surface-secondary desktop:grid desktop:grid-cols-12 desktop:gap-4"
      >
        {body}
        <span className="flex items-center gap-1 text-label text-dusk-500 desktop:col-span-9 desktop:col-start-4">
          Open report
          <Icon name="arrow-right" size="sm" />
        </span>
      </a>
    </li>
  );
}

export interface AuditViewProps {
  events: readonly AuditEvent[];
  filters: AuditFiltersState;
  nextCursor: string | null;
  canExport: boolean;
  exportAction: AuditExportAction;
}

/**
 * Screen 22: the newest enforcement action owns the list as one flat ledger
 * entry; the export control sits with the count beside the filters, and the
 * remaining entries read as a time-gutter ledger that folds to one row on the
 * tablet.
 */
export function AuditView({
  events,
  filters,
  nextCursor,
  canExport,
  exportAction,
}: AuditViewProps) {
  const filtered = hasAuditFilters(filters);

  if (events.length === 0) {
    return (
      <div className="mt-5 flex flex-col gap-4">
        <EmptyState
          title={
            filtered ? "No entries match these filters" : "No audit entries yet"
          }
          description={
            filtered
              ? "0 entries match these filters. Clear them to see the full audit log."
              : "No privileged action has been recorded yet. Enforcement actions appear here once they are written."
          }
          action={
            <ButtonLink
              variant="outline"
              href={filtered ? "/admin/audit" : "/admin"}
            >
              {filtered ? "Clear filters" : "Back to cases"}
            </ButtonLink>
          }
        />
      </div>
    );
  }

  const lead = events.find((event) => isEnforcementEvent(event.actorRole)) ?? events[0];
  const rows = lead === undefined ? [] : events.filter((event) => event.id !== lead.id);

  return (
    <div className="mt-5 flex flex-col gap-5">
      <div className="flex flex-col gap-3 border-b border-border pb-4 tablet:flex-row tablet:items-start tablet:justify-between">
        <p className="max-w-prose text-caption text-text-secondary">
          The export follows the filters above and includes every entry in the
          selected range.
        </p>
        <ExportControl
          filters={filters}
          canExport={canExport}
          action={exportAction}
        />
      </div>

      {lead !== undefined ? <LeadEvent event={lead} href={targetHref(lead)} /> : null}

      {rows.length > 0 ? (
        <section aria-labelledby="audit-rows">
          <h2
            id="audit-rows"
            className="font-mono text-caption uppercase tracking-wide text-text-secondary"
          >
            {lead === undefined ? "Entries" : "Other entries"}
          </h2>
          <ul className="mt-2">
            {rows.map((event) => (
              <EventRow key={event.id} event={event} />
            ))}
          </ul>
        </section>
      ) : null}

      {nextCursor !== null ? (
        <div>
          <ButtonLink variant="outline" href={auditHref(filters, nextCursor)}>
            Load older entries
          </ButtonLink>
        </div>
      ) : null}
    </div>
  );
}
