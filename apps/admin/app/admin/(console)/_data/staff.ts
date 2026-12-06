import { cache } from "react";

import type { Capability } from "../../../../lib/server/authorize";
import { capabilitiesFor } from "../../../../lib/server/authorize";
import { readUsableAdminSession } from "../../../../lib/server/session";
import type { StaffRole } from "../../../../lib/server/session-cookie";

export interface ConsoleStaff {
  id: string;
  displayName: string;
  role: StaffRole;
  capabilities: readonly Capability[];
}

/**
 * One session and capability resolution per request, shared by the console
 * layout and the page it renders. The role is only used to draw the chrome;
 * the admin API re-authorises every read and write (C-002).
 */
export const currentStaff = cache(async (): Promise<ConsoleStaff | null> => {
  const session = await readUsableAdminSession();
  if (session === null) return null;
  return {
    id: session.user.id,
    displayName: session.user.displayName,
    role: session.user.role,
    capabilities: capabilitiesFor(session.user.role),
  };
});
