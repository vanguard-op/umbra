import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { Alert } from "@/components/primitives/alert";
import { ButtonLink } from "@/components/primitives/button";
import { getSessionApi } from "@/lib/api/server";
import { getMessages } from "@/lib/messages";

import { memoryCopy } from "../copy";
import { ScreenHeader } from "../screen-header";
import {
  confirmMemoryAction,
  createMemoryAction,
  deleteMemoryAction,
  updateMemoryAction,
} from "./memory-actions";
import { MemoryView } from "./memory-view";

const messages = getMessages(undefined);

export const metadata: Metadata = {
  title: `Shadow memory · ${messages.shell.productName}`,
  description: memoryCopy.intro,
};

/**
 * Screen 17: the owner's memories, read server-side.
 *
 * The list excludes memories already marked deleted; a proposed or corrected memory stays visible
 * because the owner still needs to review it. Source labels are rendered from the ids the memory
 * still carries, so a deleted conversation degrades to "No source conversation is linked".
 */
export default async function ShadowMemoryPage() {
  const session = await getSessionApi();
  if (session === null) redirect("/welcome");

  const [memoriesResult, userResult] = await Promise.all([
    session.client.call("listShadowMemories", { query: { limit: 100 } }),
    session.client.call("getCurrentUser"),
  ]);

  if (!memoriesResult.ok) {
    if (memoriesResult.failure.code === "unauthenticated") redirect("/welcome");
    return (
      <div className="flex flex-col gap-8">
        <ScreenHeader
          backHref="/settings"
          backLabel={memoryCopy.back}
          title={memoryCopy.title}
          intro={memoryCopy.intro}
        />
        <Alert
          tone="error"
          title={memoryCopy.errors.title}
          action={
            <ButtonLink href="/settings/memory" variant="outline">
              {memoryCopy.errors.retry}
            </ButtonLink>
          }
        >
          {memoryCopy.errors.body}
        </Alert>
      </div>
    );
  }

  return (
    <MemoryView
      memories={memoriesResult.data.items.filter(
        (memory) => memory.status !== "deleted",
      )}
      locale={userResult.ok ? userResult.data.locale : "en-US"}
      timeZone={userResult.ok ? userResult.data.timeZone : "Etc/UTC"}
      onCreate={createMemoryAction}
      onUpdate={updateMemoryAction}
      onConfirm={confirmMemoryAction}
      onDelete={deleteMemoryAction}
    />
  );
}
