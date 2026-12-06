"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";

import { Button } from "../ui/button";
import { SelectField, TextField, type SelectOption } from "../ui/field";
import { AUDIT_ACTOR_ROLES, AUDIT_TARGET_TYPES, actorRoleLabel, targetTypeLabel } from "./labels";
import type { AuditFiltersState } from "./params";
import { auditHref, hasAuditFilters } from "./params";

const ACTOR_OPTIONS: readonly SelectOption[] = [
  { value: "all", label: "All actor roles" },
  ...AUDIT_ACTOR_ROLES.map((role) => ({
    value: role,
    label: actorRoleLabel(role),
  })),
];

const TARGET_OPTIONS: readonly SelectOption[] = [
  { value: "all", label: "All target types" },
  ...AUDIT_TARGET_TYPES.map((type) => ({
    value: type,
    label: targetTypeLabel(type),
  })),
];

export interface AuditFiltersProps {
  filters: AuditFiltersState;
}

/**
 * Screen 22 filters. The actor role and target type apply on choice; the open
 * action name and the date range apply together on submit. Every value lives in
 * the URL, so a filtered audit view reproduces from a link.
 */
export function AuditFilters({ filters }: AuditFiltersProps) {
  const router = useRouter();
  const [draft, setDraft] = useState(filters);
  const filtered = hasAuditFilters(filters);

  useEffect(() => {
    setDraft(filters);
  }, [
    filters.actorRole,
    filters.action,
    filters.targetType,
    filters.from,
    filters.to,
  ]);

  function apply(next: Partial<AuditFiltersState>): void {
    const merged = { ...draft, ...next };
    setDraft(merged);
    router.push(auditHref(merged, null));
  }

  function onSubmit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    router.push(auditHref(draft, null));
  }

  return (
    <form
      onSubmit={onSubmit}
      aria-label="Audit filters"
      className="flex flex-col gap-3 border-y border-border bg-surface py-4"
    >
      <p className="font-mono text-caption uppercase tracking-wide text-text-secondary">
        Filter the ledger
      </p>
      <div className="grid gap-3 tablet:grid-cols-2 desktop:grid-cols-3">
        <SelectField
          id="audit-actor-role"
          label="Actor role"
          value={draft.actorRole}
          options={ACTOR_OPTIONS}
          onChange={(event) =>
            apply({
              actorRole: event.target.value as AuditFiltersState["actorRole"],
            })
          }
        />
        <SelectField
          id="audit-target-type"
          label="Target type"
          value={draft.targetType}
          options={TARGET_OPTIONS}
          onChange={(event) =>
            apply({
              targetType: event.target.value as AuditFiltersState["targetType"],
            })
          }
        />
        <TextField
          id="audit-action"
          label="Action"
          hint="An exact action name, such as suspend_shadow."
          value={draft.action}
          maxLength={120}
          className="tablet:col-span-2 desktop:col-span-1"
          onChange={(event) => setDraft({ ...draft, action: event.target.value })}
        />
      </div>

      <div className="grid gap-3 tablet:grid-cols-2 desktop:grid-cols-3">
        <TextField
          id="audit-from"
          label="From"
          type="date"
          hint="Inclusive, UTC."
          value={draft.from}
          max={draft.to.length > 0 ? draft.to : undefined}
          onChange={(event) => setDraft({ ...draft, from: event.target.value })}
        />
        <TextField
          id="audit-to"
          label="To"
          type="date"
          hint="Inclusive, UTC."
          value={draft.to}
          min={draft.from.length > 0 ? draft.from : undefined}
          onChange={(event) => setDraft({ ...draft, to: event.target.value })}
        />
        <div className="flex flex-wrap items-end gap-2">
          <Button type="submit" variant="secondary">
            Apply filters
          </Button>
          <Button
            type="button"
            variant="ghost"
            onClick={() => router.push("/admin/audit")}
            disabled={!filtered}
          >
            Clear filters
          </Button>
        </div>
      </div>

      <p className="text-caption text-text-secondary">
        {filtered
          ? "Filters apply to the entries on this page and to the export."
          : "Newest first. Times are shown in UTC."}
      </p>
    </form>
  );
}
