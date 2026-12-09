"use client";

/**
 * The single way into the owner-shadow conversation when none exists yet (Screen 7 → Shadow row,
 * Screen 7 → Empty; Flow 12). It creates the conversation on first use, so the hub never shows a
 * type picker or a dead end.
 */
import { useActionState } from "react";

import { Alert, Button } from "../../../components/primitives";

export interface TalkToShadowState {
  readonly status: "idle" | "failed";
  readonly message: string;
}

export interface TalkToShadowFormProps {
  readonly label: string;
  readonly action: (state: TalkToShadowState) => Promise<TalkToShadowState>;
  /** The empty state leads with the action; the pinned row keeps it quiet. */
  readonly variant?: "primary" | "secondary" | "outline" | "ghost";
  readonly className?: string;
}

const INITIAL: TalkToShadowState = { status: "idle", message: "" };

export function TalkToShadowForm({
  label,
  action,
  variant = "primary",
  className,
}: TalkToShadowFormProps) {
  const [state, submit, pending] = useActionState(action, INITIAL);

  return (
    <form action={submit} className="flex flex-col gap-2">
      <Button
        type="submit"
        variant={variant}
        isPending={pending}
        {...(className === undefined ? {} : { className })}
      >
        {label}
      </Button>
      {state.status === "failed" ? <Alert tone="error">{state.message}</Alert> : null}
    </form>
  );
}
