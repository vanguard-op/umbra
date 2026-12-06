import { redirect } from "next/navigation";
import { Suspense, type ReactNode } from "react";

import {
  OwnerIdentitySkeleton,
  OwnerShell,
  type NavDestination,
} from "@/components/shell";
import { OwnerIdentityLoader } from "@/components/shell/owner-identity-loader";
import { hasUsableSession, readSession } from "@/lib/auth";
import { getMessages } from "@/lib/messages";

/**
 * Authenticated owner shell (Screens 6, 7, 8, 9, 12–18).
 *
 * Middleware already redirects a signed-out deep link to Welcome with a return path and rotates an
 * expired access token in place; this server gate is the second check, so an owner route can never
 * render with an unusable session. The identity read streams behind its skeleton and never blocks
 * the shell's first paint.
 */
export default async function OwnerLayout({ children }: { readonly children: ReactNode }) {
  const session = await readSession();
  if (session === null || !hasUsableSession(session)) {
    redirect("/welcome");
  }

  const messages = getMessages(undefined);
  const destinations: readonly NavDestination[] = [
    { href: "/home", label: messages.navigation.home, icon: "home" },
    { href: "/threads", label: messages.navigation.conversations, icon: "conversations" },
    { href: "/friends", label: messages.navigation.friends, icon: "friends" },
    { href: "/settings", label: messages.navigation.settings, icon: "settings" },
  ];

  const identityProps = {
    signedInAs: messages.shell.signedInAs,
    settingsLabel: messages.shell.openSettings,
    fallbackName: messages.shell.accountFallback,
  } as const;

  return (
    <OwnerShell
      destinations={destinations}
      labels={{
        skipToContent: messages.shell.skipToContent,
        primaryNavigation: messages.shell.primaryNavigation,
        productName: messages.shell.productName,
        brandHome: messages.shell.brandHome,
      }}
      headerIdentity={
        <Suspense fallback={<OwnerIdentitySkeleton variant="header" />}>
          <OwnerIdentityLoader variant="header" {...identityProps} />
        </Suspense>
      }
      railIdentity={
        <Suspense fallback={<OwnerIdentitySkeleton variant="rail" />}>
          <OwnerIdentityLoader variant="rail" {...identityProps} />
        </Suspense>
      }
    >
      {children}
    </OwnerShell>
  );
}
