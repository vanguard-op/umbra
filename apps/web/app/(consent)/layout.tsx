import type { ReactNode } from "react";

import { ConsentShell } from "@/components/shell";
import { getMessages } from "@/lib/messages";

/**
 * Recipient invitation and consent chrome. The invite link opens for a signed-out visitor, needs
 * no install, and never shows the owner shell.
 */
export default function ConsentLayout({ children }: { readonly children: ReactNode }) {
  const messages = getMessages(undefined);

  return (
    <ConsentShell
      labels={{
        skipToContent: messages.shell.skipToContent,
        productName: messages.shell.productName,
      }}
    >
      {children}
    </ConsentShell>
  );
}
