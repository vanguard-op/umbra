import type { Metadata } from "next";

import { getSessionApi } from "@/lib/api/server";
import { sanitizeReturnPath } from "@/lib/auth/return-path";

import { ShadowForm, type ShadowInitialValues } from "./shadow-form";

export const metadata: Metadata = {
  title: "Your shadow",
};

interface ShadowPageProps {
  readonly searchParams: Promise<{
    readonly next?: string | string[];
  }>;
}

function first(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

/**
 * Screen 5: Shadow Introduction (FEAT-002, FEAT-013, Flow 1).
 *
 * A new account may not have a shadow yet, so a 404 is the normal empty state and the form starts
 * blank. Any other gateway failure becomes the screen's load-error state with a retry, and a
 * saved shadow is loaded so the owner can change its name or tone.
 */
export default async function ShadowPage({ searchParams }: ShadowPageProps) {
  const params = await searchParams;
  const next = sanitizeReturnPath(first(params.next));

  const api = await getSessionApi();
  let initial: ShadowInitialValues | null = null;
  let loadError = true;

  if (api !== null) {
    const current = await api.client.call("getCurrentShadow");
    if (current.ok) {
      initial = { name: current.data.name, tone: current.data.tone };
      loadError = false;
    } else if (current.failure.code === "not_found") {
      loadError = false;
    }
  }

  return (
    <ShadowForm
      initial={initial}
      loadError={loadError}
      {...(next === null ? {} : { next })}
    />
  );
}
