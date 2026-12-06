import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { ageDestinationFor, sanitizeReturnPath } from "@/lib/auth/return-path";
import { readSession } from "@/lib/auth/session";
import { getSessionApi } from "@/lib/api/server";

import { getOnboardingCopy } from "../onboarding-copy";
import { AgeForm } from "./age-form";

export const metadata: Metadata = {
  title: "Age confirmation",
};

interface AgePageProps {
  readonly searchParams: Promise<{
    readonly next?: string | string[];
  }>;
}

function first(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

/**
 * Screen 2: Age Attestation (FEAT-001, Flow 1).
 *
 * The confirmation control and the age-floor explanation own the screen. A signed-in account is
 * checked against the gateway: a settled account returns to the authenticated default, while a
 * pending account stays here and records the attestation that unblocks the rest of the product.
 */
export default async function AgePage({ searchParams }: AgePageProps) {
  const params = await searchParams;
  const next = sanitizeReturnPath(first(params.next));
  const copy = getOnboardingCopy();

  const session = await readSession();
  let pending = false;

  if (session !== null) {
    const api = await getSessionApi();
    if (api !== null) {
      const current = await api.client.call("getCurrentUser");
      if (current.ok) {
        const destination = ageDestinationFor(current.data.status);
        if (destination !== null) redirect(destination);
        pending = true;
      }
    }
  }

  return (
    <section className="mx-auto flex w-full max-w-xl flex-col gap-7 py-4 tablet:py-6 desktop:py-8">
      <div className="flex flex-col gap-3">
        <p className="text-caption text-text-secondary">{copy.age.stepCount}</p>
        <h1 className="text-display-2 text-text-primary">
          {pending ? copy.age.pendingTitle : copy.age.title}
        </h1>
        <p className="text-body-lg text-text-secondary">
          {pending ? copy.age.pendingBody : copy.age.lede}
        </p>
      </div>

      <AgeForm pending={pending} {...(next === null ? {} : { next })} />
    </section>
  );
}
