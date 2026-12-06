import { redirect } from "next/navigation";
import type { ReactNode } from "react";

import { OnboardingShell } from "@/components/shell";
import { hasUsableSession, readSession } from "@/lib/auth";
import { getMessages } from "@/lib/messages";

/**
 * Authenticated pre-shell (Screens 4 and 5). The session gate repeats the middleware check on the
 * server so an onboarding route can never render without a usable refresh credential; middleware
 * owns the return-path redirect for a signed-out deep link.
 */
export default async function OnboardingLayout({
  children,
}: {
  readonly children: ReactNode;
}) {
  const session = await readSession();
  if (session === null || !hasUsableSession(session)) {
    redirect("/welcome");
  }

  const messages = getMessages(undefined);
  const steps = [
    {
      path: "/onboarding/profile",
      name: messages.onboarding.stepNames.profile,
      count: messages.onboarding.stepCounts.profile,
    },
    {
      path: "/onboarding/shadow",
      name: messages.onboarding.stepNames.shadow,
      count: messages.onboarding.stepCounts.shadow,
    },
  ] as const;

  return (
    <OnboardingShell
      steps={steps}
      labels={{
        skipToContent: messages.shell.skipToContent,
        back: messages.shell.back,
      }}
    >
      {children}
    </OnboardingShell>
  );
}
