"use server";

import { revalidatePath } from "next/cache";

import type { components } from "../../../../lib/api/schema";

import type { MemoryKind } from "../format";
import { actionFailure, ownerClient } from "../session";
import type { ActionResult } from "../types";

const KINDS: readonly MemoryKind[] = ["preference", "boundary", "relationship", "fact"];

function validContent(value: string): boolean {
  const content = value.trim();
  return content.length > 0 && content.length <= 500;
}

/** Creates a memory the owner adds directly (C-001 `createShadowMemory`, Screen 17, FEAT-002). */
export async function createMemoryAction(input: {
  kind: MemoryKind;
  content: string;
}): Promise<ActionResult> {
  if (!KINDS.includes(input.kind) || !validContent(input.content)) {
    return { ok: false, code: "invalid" };
  }

  const owner = await ownerClient();
  if (!owner.ok) return actionFailure(owner.failure);

  const body: components["schemas"]["CreateShadowMemoryRequest"] = {
    kind: input.kind,
    content: input.content.trim(),
  };
  const result = await owner.client.call("createShadowMemory", { body });
  if (!result.ok) return actionFailure(result.failure);
  revalidatePath("/settings/memory");
  // Home's Your shadow card names a proposed memory, so it follows every memory write (Screen 6).
  revalidatePath("/home");
  return { ok: true };
}

/** Corrects a memory's statement (C-001 `updateShadowMemory`, Screen 17, FEAT-002). */
export async function updateMemoryAction(input: {
  memoryId: string;
  content: string;
}): Promise<ActionResult> {
  if (input.memoryId.length === 0 || !validContent(input.content)) {
    return { ok: false, code: "invalid" };
  }

  const owner = await ownerClient();
  if (!owner.ok) return actionFailure(owner.failure);

  const body: components["schemas"]["UpdateShadowMemoryRequest"] = {
    content: input.content.trim(),
  };
  const result = await owner.client.call("updateShadowMemory", {
    path: { memoryId: input.memoryId },
    body,
  });
  if (!result.ok) return actionFailure(result.failure);
  revalidatePath("/settings/memory");
  // Home's Your shadow card names a proposed memory, so it follows every memory write (Screen 6).
  revalidatePath("/home");
  return { ok: true };
}

/** Deletes a memory so the shadow stops citing it immediately (C-001, Screen 17, FEAT-002). */
export async function deleteMemoryAction(memoryId: string): Promise<ActionResult> {
  if (memoryId.length === 0) return { ok: false, code: "invalid" };

  const owner = await ownerClient();
  if (!owner.ok) return actionFailure(owner.failure);

  const result = await owner.client.call("deleteShadowMemory", { path: { memoryId } });
  if (!result.ok) return actionFailure(result.failure);
  revalidatePath("/settings/memory");
  // Home's Your shadow card names a proposed memory, so it follows every memory write (Screen 6).
  revalidatePath("/home");
  return { ok: true };
}

/**
 * Confirms a proposed memory from Screen 17 (C-001 `updateShadowMemory`, FEAT-002). The content
 * the owner sees in the editor is saved with the confirmation, so a corrected statement and its
 * activation are one write.
 */
export async function confirmMemoryAction(input: {
  memoryId: string;
  content: string;
}): Promise<ActionResult> {
  if (input.memoryId.length === 0 || !validContent(input.content)) {
    return { ok: false, code: "invalid" };
  }

  const owner = await ownerClient();
  if (!owner.ok) return actionFailure(owner.failure);

  const body: components["schemas"]["UpdateShadowMemoryRequest"] = {
    content: input.content.trim(),
    status: "active",
  };
  const result = await owner.client.call("updateShadowMemory", {
    path: { memoryId: input.memoryId },
    body,
  });
  if (!result.ok) return actionFailure(result.failure);
  revalidatePath("/settings/memory");
  // Home's Your shadow card names a proposed memory, so it follows every memory write (Screen 6).
  revalidatePath("/home");
  return { ok: true };
}
