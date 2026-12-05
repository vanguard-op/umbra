"use client";

import { useTransition } from "react";

import { Button } from "../../../../components/primitives";

import { switchAccountAction } from "./consent-actions";

export interface SwitchAccountButtonProps {
  /** The path to resume after signing in, normally this invitation. */
  returnTo: string;
  label: string;
}

/**
 * Clears the current session and restarts the signed-out flow with this route as the return path
 * (Flow 2, alternate path D). The action sanitises the target before redirecting.
 */
export function SwitchAccountButton({ returnTo, label }: SwitchAccountButtonProps) {
  const [pending, startTransition] = useTransition();

  return (
    <Button
      variant="ghost"
      className="self-start"
      disabled={pending}
      onClick={() =>
        startTransition(async () => {
          await switchAccountAction(returnTo);
        })
      }
    >
      {label}
    </Button>
  );
}
