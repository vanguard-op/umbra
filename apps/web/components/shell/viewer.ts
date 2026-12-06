import { cache } from "react";

import { getSessionApi } from "@/lib/api/server";

export interface ViewerIdentity {
  readonly displayName: string;
}

/**
 * The signed-in owner's display name for the shell chrome. React `cache` folds the layout's two
 * identity slots into one gateway read per request; a failure yields the neutral fallback name
 * instead of blocking the shell, and the page keeps its own error treatment.
 */
export const loadViewerIdentity = cache(async (): Promise<ViewerIdentity | null> => {
  const api = await getSessionApi();
  if (api === null) return null;

  const result = await api.client.call("getCurrentUser");
  if (!result.ok) return null;

  return { displayName: result.data.displayName };
});
