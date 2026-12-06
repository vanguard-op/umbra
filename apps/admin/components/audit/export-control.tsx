"use client";

import { useEffect, useState } from "react";

import type { AuditExport } from "../../lib/server/admin-api";
import { formatUtc } from "../../lib/format";
import { Alert } from "../ui/alert";
import { Button } from "../ui/button";
import type {
  AuditExportAction,
  AuditExportFailureCode,
  AuditExportOutcome,
} from "./actions";
import type { AuditFiltersState } from "./params";
import { auditQueryFromFilters } from "./params";

function exportFailureCopy(code: AuditExportFailureCode): string {
  switch (code) {
    case "forbidden":
      return "Audit export needs an enforcement role.";
    case "unauthenticated":
      return "Your session ended. Sign in again to export the audit log.";
    case "unavailable":
      return "The audit store is unavailable, so no export was produced. Try again.";
    case "network":
      return "The console could not reach the audit service. No export was produced.";
    case "rate_limited":
      return "Too many export requests. Wait a moment, then try again.";
    case "failed":
      return "The export could not be produced. Nothing was changed.";
  }
}

function download(data: AuditExport): void {
  if (typeof URL.createObjectURL !== "function") return;
  const blob = new Blob([JSON.stringify(data, null, 2)], {
    type: "application/json",
  });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `umbra-audit-${new Date().toISOString().slice(0, 10)}.json`;
  anchor.click();
  URL.revokeObjectURL(url);
}

export interface ExportControlProps {
  filters: AuditFiltersState;
  canExport: boolean;
  action: AuditExportAction;
}

/**
 * The Screen 22 export control. The gateway returns `truncated` from a server
 * count, so the notice never depends on the rows already rendered in the list.
 * Support can read the log but cannot export it; the boundary is stated once
 * instead of showing a disabled button.
 */
export function ExportControl({
  filters,
  canExport,
  action,
}: ExportControlProps) {
  const [pending, setPending] = useState(false);
  const [failure, setFailure] = useState<AuditExportFailureCode | null>(null);
  const [exported, setExported] = useState<AuditExport | null>(null);

  useEffect(() => {
    setExported(null);
    setFailure(null);
  }, [
    filters.actorRole,
    filters.action,
    filters.targetType,
    filters.from,
    filters.to,
  ]);

  if (!canExport) {
    return (
      <p className="text-caption text-text-secondary">
        Audit export needs a Trust &amp; Safety role.
      </p>
    );
  }

  async function run(): Promise<void> {
    setPending(true);
    setFailure(null);
    setExported(null);
    let outcome: AuditExportOutcome;
    try {
      outcome = await action(auditQueryFromFilters(filters));
    } catch {
      outcome = { ok: false, code: "failed" };
    }
    setPending(false);
    if (!outcome.ok) {
      setFailure(outcome.code);
      return;
    }
    setExported(outcome.data);
    download(outcome.data);
  }

  return (
    <div className="flex flex-col items-start gap-2">
      <Button
        variant="outline"
        onClick={() => void run()}
        disabled={pending}
        aria-describedby="audit-export-note"
      >
        {pending ? "Preparing export…" : "Export log"}
      </Button>
      <p id="audit-export-note" className="text-caption text-text-secondary">
        JSON export of the filtered range, capped at 10,000 entries.
      </p>

      {failure !== null ? (
        <Alert tone="danger" title="Export unavailable" live="assertive">
          {exportFailureCopy(failure)}
        </Alert>
      ) : null}

      {exported !== null && exported.truncated ? (
        <Alert tone="warning" title="Export limited to 10,000 entries" live="polite">
          This range is larger than the export cap. The file keeps the first 10,000
          entries and sets <span className="font-mono">truncated</span>; narrow the date
          range to export the rest.
        </Alert>
      ) : null}

      {exported !== null && !exported.truncated ? (
        <Alert tone="success" title="Export ready" live="polite">
          {exported.items.length}{" "}
          {exported.items.length === 1 ? "entry" : "entries"} exported at{" "}
          <time className="font-mono" dateTime={exported.generatedAt}>
            {formatUtc(exported.generatedAt)}
          </time>
          .
        </Alert>
      ) : null}
    </div>
  );
}
