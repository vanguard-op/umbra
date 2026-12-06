import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { AuditError } from "../../../../components/audit/audit-error";
import { AuditFilters } from "../../../../components/audit/audit-filters";
import { AuditView } from "../../../../components/audit/audit-view";
import {
  auditHref,
  auditQueryFromFilters,
  parseAuditFilters,
} from "../../../../components/audit/params";
import { exportAuditAction } from "../../../actions/audit";
import { listAuditEvents } from "../../../../lib/server/admin-api";
import { adminSignInPathFor } from "../../../../lib/server/return-path";
import { readUsableAdminSession } from "../../../../lib/server/session";
import { currentStaff } from "../_data/staff";

export const metadata: Metadata = {
  title: "Audit log · Umbra",
  description: "The append-only record of privileged Trust and Safety actions.",
};

export const dynamic = "force-dynamic";

type SearchParams = Promise<Record<string, string | string[] | undefined>>;

function firstValue(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

/**
 * Screen 22: the audit log, newest first. The actor role, action, target type,
 * and date range are URL search params read on the server, so a filtered view
 * reproduces from a link. Every role that can read a case can read the log;
 * only an enforcement role can export it.
 */
export default async function AuditLogPage({
  searchParams,
}: Readonly<{ searchParams: SearchParams }>) {
  const staff = await currentStaff();
  if (staff === null) redirect(adminSignInPathFor("/admin/audit", ""));

  const params = await searchParams;
  const filters = parseAuditFilters(params);
  const cursor = firstValue(params.cursor);
  const retryHref = auditHref(filters, cursor);

  const session = await readUsableAdminSession();
  if (session === null) redirect(adminSignInPathFor(retryHref, "", true));

  const result = await listAuditEvents(session.accessToken, {
    ...auditQueryFromFilters(filters),
    cursor,
    limit: 50,
  });

  if (!result.ok && result.failure.code === "unauthenticated") {
    redirect(adminSignInPathFor(retryHref, "", true));
  }

  const canExport = staff.capabilities.includes("resolve_case");

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-6 tablet:px-6 desktop:px-8">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-caption uppercase tracking-wide text-text-secondary">
            Trust &amp; Safety · Audit desk
          </p>
          <h1 className="mt-1 font-display text-display-2 text-text-primary">
            Audit log
          </h1>
          <p className="mt-2 max-w-prose text-body text-text-secondary">
            Every privileged action, with its actor, target, reason, and time. The
            log is append-only; entries cannot be edited or removed.
          </p>
        </div>
        <p className="font-mono text-caption text-text-secondary">
          {result.ok
            ? `${result.data.items.length} ${
                result.data.items.length === 1 ? "entry" : "entries"
              } on this page`
            : "Audit log unavailable"}
        </p>
      </header>

      <div className="mt-4">
        <AuditFilters filters={filters} />
      </div>

      {result.ok ? (
        <AuditView
          events={result.data.items}
          filters={filters}
          nextCursor={result.data.nextCursor}
          canExport={canExport}
          exportAction={exportAuditAction}
        />
      ) : (
        <AuditError code={result.failure.code} retryHref={retryHref} />
      )}
    </div>
  );
}
