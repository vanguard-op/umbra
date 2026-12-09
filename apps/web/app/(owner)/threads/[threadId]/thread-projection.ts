/**
 * Runtime projection of the C-001 envelopes Screen 8 now consumes.
 *
 * The committed generated client predates C-001 revisions 5, 8, and 15, so `schema.d.ts` does not
 * yet carry `ThreadMessage.hold`, `ApprovalDecision.previousAction`, the `held`/`blocked` delivery
 * states, or `Message.memoryOutcome`. These readers narrow the payload once, at the server boundary,
 * so the screen only ever sees validated data and no call site casts the contract away. When the
 * generated client catches up, only this module changes.
 */
import type {
  Action,
  Approval,
  ApprovalDecision,
  DeliveryStatus,
  HeldMessage,
  HoldCategory,
  HoldStatus,
  MemoryOutcome,
  Message,
} from "./thread-types";

const DELIVERY_STATUSES: readonly DeliveryStatus[] = [
  "sent",
  "delivered",
  "failed",
  "held",
  "blocked",
];

const HOLD_CATEGORIES: readonly HoldCategory[] = [
  "self_harm",
  "violence",
  "sexual",
  "coercion",
  "unclassified",
];

const HOLD_STATUSES: readonly HoldStatus[] = ["held", "cleared", "blocked"];

const MEMORY_OUTCOMES: readonly MemoryOutcome[] = [
  "proposed",
  "nothing_extracted",
  "limited",
];

const ACTION_STATUSES: readonly Action["status"][] = [
  "proposed",
  "approved",
  "denied",
  "executed",
  "failed",
  "undone",
  "cancelled",
];

const ACTION_CATEGORIES: readonly Action["category"][] = [
  "messaging",
  "scheduling",
  "purchase",
  "data_share",
];

const ACTION_RISK_LEVELS: readonly Action["riskLevel"][] = ["low", "medium", "high"];

const ACTION_TARGET_SERVICES: readonly Action["targetService"][] = [
  "email",
  "calendar",
  "none",
];

const APPROVAL_STATUSES: readonly Approval["status"][] = [
  "pending",
  "approved",
  "denied",
  "expired",
];

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isOneOf<T extends string>(value: unknown, allowed: readonly T[]): value is T {
  return typeof value === "string" && allowed.some((candidate) => candidate === value);
}

function readDeliveryStatus(value: unknown): DeliveryStatus | null {
  return isOneOf(value, DELIVERY_STATUSES) ? value : null;
}

function readHoldCategory(value: unknown): HoldCategory | null {
  return isOneOf(value, HOLD_CATEGORIES) ? value : null;
}

function readHoldStatus(value: unknown): HoldStatus | null {
  return isOneOf(value, HOLD_STATUSES) ? value : null;
}

/** Null is the declared "no outcome"; an unknown value is dropped like an absent one. */
function readMemoryOutcome(value: unknown): MemoryOutcome | null | undefined {
  if (value === undefined) return undefined;
  if (value === null) return null;
  return isOneOf(value, MEMORY_OUTCOMES) ? value : undefined;
}

function readSeverity(value: unknown): number | null | undefined {
  if (value === undefined) return undefined;
  if (value === null) return null;
  if (typeof value !== "number" || !Number.isFinite(value) || value < 0 || value > 1) return undefined;
  return value;
}

/**
 * Reads one Message from either C-001 shape: the current `Message` projection or the
 * `ThreadMessage` envelope that pairs a Message with its hold. Returns null for a payload that does
 * not carry the required entity properties, so a malformed item is skipped instead of half-rendered.
 */
function readMessage(value: Record<string, unknown>): Message | null {
  if (
    typeof value.id !== "string" ||
    typeof value.threadId !== "string" ||
    typeof value.body !== "string" ||
    typeof value.disclosureLabel !== "string" ||
    typeof value.createdAt !== "string"
  ) {
    return null;
  }
  if (
    value.senderType !== "human" &&
    value.senderType !== "shadow" &&
    value.senderType !== "system"
  ) {
    return null;
  }
  const status = readDeliveryStatus(value.status);
  if (status === null) return null;
  const memoryOutcome = readMemoryOutcome(value.memoryOutcome);

  return {
    id: value.id,
    threadId: value.threadId,
    senderType: value.senderType,
    body: value.body,
    disclosureLabel: value.disclosureLabel,
    status,
    createdAt: value.createdAt,
    ...(typeof value.senderUserId === "string" ? { senderUserId: value.senderUserId } : {}),
    ...(typeof value.senderShadowId === "string" ? { senderShadowId: value.senderShadowId } : {}),
    ...(memoryOutcome === undefined ? {} : { memoryOutcome }),
  };
}

/** Reads the sender-facing hold projection; `reviewedByUserId` is deliberately never read. */
function readHold(value: unknown, fallbackMessageId: string): HeldMessage | null {
  if (!isRecord(value)) return null;
  const category = readHoldCategory(value.category);
  const status = readHoldStatus(value.status);
  const reason = typeof value.reason === "string" ? value.reason : null;
  const messageId =
    typeof value.messageId === "string" && value.messageId.length > 0
      ? value.messageId
      : fallbackMessageId;
  if (category === null || status === null || reason === null) return null;

  const severity = readSeverity(value.severity);
  return {
    messageId,
    category,
    reason,
    status,
    ...(severity === undefined ? {} : { severity }),
  };
}

export interface ThreadHistory {
  messages: Message[];
  heldMessages: HeldMessage[];
}

/**
 * Projects a message page into the screen's message list and the holds keyed to it. Supports both
 * the `ThreadMessage` envelope and a Message that carries its hold inline, so the screen works
 * while the generated client and the gateway catch up to C-001 revision 8.
 */
export function readThreadHistory(value: unknown): ThreadHistory {
  if (!Array.isArray(value)) return { messages: [], heldMessages: [] };

  const messages: Message[] = [];
  const heldMessages: HeldMessage[] = [];

  for (const item of value) {
    if (!isRecord(item)) continue;
    const candidate = isRecord(item.message) ? item.message : item;
    const message = readMessage(candidate);
    if (message === null) continue;
    messages.push(message);

    const hold = readHold(isRecord(item.hold) ? item.hold : candidate.hold, message.id);
    if (hold !== null) heldMessages.push(hold);
  }

  return { messages, heldMessages };
}

function isApproval(value: unknown): value is Approval {
  return (
    isRecord(value) &&
    typeof value.id === "string" &&
    typeof value.actionId === "string" &&
    typeof value.ownerUserId === "string" &&
    isOneOf(value.status, APPROVAL_STATUSES) &&
    typeof value.createdAt === "string" &&
    typeof value.expiresAt === "string"
  );
}

function isAction(value: unknown): value is Action {
  return (
    isRecord(value) &&
    typeof value.id === "string" &&
    typeof value.threadId === "string" &&
    typeof value.actorShadowId === "string" &&
    typeof value.ownerUserId === "string" &&
    isOneOf(value.category, ACTION_CATEGORIES) &&
    isOneOf(value.targetService, ACTION_TARGET_SERVICES) &&
    typeof value.description === "string" &&
    isOneOf(value.riskLevel, ACTION_RISK_LEVELS) &&
    isOneOf(value.status, ACTION_STATUSES) &&
    typeof value.reversible === "boolean" &&
    typeof value.costCents === "number" &&
    typeof value.createdAt === "string"
  );
}

/** Reads the decision response, keeping `previousAction` only when the owner's edit produced it. */
export function readApprovalDecision(value: unknown): ApprovalDecision | null {
  if (!isRecord(value) || !isApproval(value.approval) || !isAction(value.action)) return null;
  return {
    approval: value.approval,
    action: value.action,
    ...(isAction(value.previousAction) ? { previousAction: value.previousAction } : {}),
  };
}
