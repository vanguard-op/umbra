"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { Button, TextField } from "../ui";

/**
 * The only route to a case until the queue ships (Screen 21; FEAT-014).
 *
 * The landing accepts a case identifier and opens its detail page. The
 * identifier is encoded into a single path segment so a pasted value cannot
 * become a different route.
 */
export function OpenCaseForm() {
  const router = useRouter();
  const [caseId, setCaseId] = useState("");

  const identifier = caseId.trim();
  const canOpen = identifier.length > 0;

  const open = () => {
    if (!canOpen) return;
    router.push(`/admin/reports/${encodeURIComponent(identifier)}`);
  };

  return (
    <form
      className="flex flex-col gap-4"
      onSubmit={(event) => {
        event.preventDefault();
        open();
      }}
    >
      <TextField
        label="Case identifier"
        name="caseId"
        value={caseId}
        onChange={(event) => setCaseId(event.target.value)}
        hint="Paste the identifier from a case link or review request."
        autoComplete="off"
        autoFocus
      />
      <Button type="submit" disabled={!canOpen}>
        Open case
      </Button>
    </form>
  );
}
