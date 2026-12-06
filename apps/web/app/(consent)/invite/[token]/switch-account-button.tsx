"use client";

import { useTransition } from "react";

import { Button } from "@/components/primitives";

import { switchAccountAction } from "./consent-actions";

export interface SwitchAccountButtonProps {
  readonly returnTo: string;
  readonly label: string;
}

/**
 * Flow 2, alternate path D: signs the current account out and returns to this invitation so the
 * visitor can sign in as the recipient. The server action clears the HttpOnly session; the browser
 * never touches a token.
 */
export function SwitchAccountButton({ returnTo, label }: SwitchAccountButtonProps) {
  const [pending, startTransition] = useTransition();

  return (
    <Button
      type="button"
      variant="ghost"
      className="px-0"
      disabled={pending}
      aria-busy={pending || undefined}
      onClick={() => {
        startTransition(async () => {
          await switchAccountAction(returnTo);
        });
      }}
    >
      {label}
    </Button>
  );
}
