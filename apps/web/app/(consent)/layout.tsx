import type { ReactNode } from "react";

import { ConsentShell } from "../../components/shell";

/**
 * Chrome for the recipient invitation and consent group (Flow 2: Friend Invitation and Consent).
 *
 * The consent route must complete for a signed-out visitor who has no install and may have no
 * account, so this layout renders the minimal shell for everyone: no session gate, no owner
 * navigation, and no product telemetry.
 */
export default function ConsentLayout({ children }: { children: ReactNode }) {
  return <ConsentShell>{children}</ConsentShell>;
}
