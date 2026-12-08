"use client";

/**
 * Starts the owner's own conversation from Screen 6's Your shadow card (Screen 6 → Your shadow
 * card, Start; Flow 7 step 1). Opening an existing conversation is a read the server action does
 * before it creates anything, so the card never opens a second owner-shadow thread.
 */
import { useActionState } from "react";

import { Alert, Button } from "../../../components/primitives";

import { homeCopy } from "./copy";
import type { ShadowStartState } from "./shadow-thread-actions";

export interface ShadowStartFormProps {
  readonly action: (state: ShadowStartState) => Promise<ShadowStartState>;
}

const INITIAL: ShadowStartState = { status: "idle", message: "" };

export function ShadowStartForm({ action }: ShadowStartFormProps) {
  const [state, submit, pending] = useActionState(action, INITIAL);

  return (
    <form action={submit} className="flex flex-col gap-2">
      <div>
        <Button type="submit" isPending={pending}>
          {homeCopy.shadow.startAction}
        </Button>
      </div>
      {state.status === "failed" ? (
        <Alert tone="error">{state.message}</Alert>
      ) : null}
    </form>
  );
}
