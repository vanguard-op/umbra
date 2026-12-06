import type { ReactNode } from "react";

import { PublicShell } from "@/components/shell";
import { getMessages } from "@/lib/messages";

/**
 * Signed-out chrome for Welcome, Age Attestation, and Create Account (Flow 1).
 *
 * The route group carries no app navigation: these screens introduce the product and start the
 * account flow.
 */
export default function PublicLayout({ children }: { readonly children: ReactNode }) {
  const messages = getMessages(undefined);

  return (
    <PublicShell
      labels={{
        skipToContent: messages.shell.skipToContent,
        productName: messages.shell.productName,
        brandHome: messages.shell.brandHome,
      }}
    >
      {children}
    </PublicShell>
  );
}
