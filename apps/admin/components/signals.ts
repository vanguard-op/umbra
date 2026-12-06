import type {
  HoldStatus,
  MessageStatus,
  ReportCategory,
  ReportStatus,
  ThreadKind,
} from "../lib/server/admin-api";
import type { BadgeTone } from "./ui/badge";

export type Priority = "high" | "medium" | "low";

const HIGH_PRIORITY: ReadonlySet<ReportCategory> = new Set([
  "self_harm",
  "sexual",
  "safety",
]);

const MEDIUM_PRIORITY: ReadonlySet<ReportCategory> = new Set([
  "harassment",
  "impersonation",
  "privacy",
]);

/**
 * The queue contract carries no severity field, so the console groups cases by
 * the category the reviewer acts on. High covers the safety-critical classes;
 * spam is the only low class. The label always travels with the colour.
 */
export function priorityFor(category: ReportCategory): Priority {
  if (HIGH_PRIORITY.has(category)) return "high";
  if (MEDIUM_PRIORITY.has(category)) return "medium";
  return "low";
}

export function priorityLabel(priority: Priority): string {
  switch (priority) {
    case "high":
      return "High priority";
    case "medium":
      return "Medium priority";
    case "low":
      return "Low priority";
  }
}

/** The ledger's Priority column already carries the noun; the cell stays short. */
export function priorityShortLabel(priority: Priority): string {
  switch (priority) {
    case "high":
      return "High";
    case "medium":
      return "Medium";
    case "low":
      return "Low";
  }
}

export function priorityTone(priority: Priority): BadgeTone {
  switch (priority) {
    case "high":
      return "danger";
    case "medium":
      return "warning";
    case "low":
      return "neutral";
  }
}

export function reportStatusTone(status: ReportStatus): BadgeTone {
  switch (status) {
    case "open":
      return "accent";
    case "triaged":
      return "warning";
    case "resolved":
      return "success";
    case "dismissed":
      return "neutral";
  }
}

export function holdStatusTone(status: HoldStatus): BadgeTone {
  switch (status) {
    case "held":
      return "danger";
    case "cleared":
      return "success";
    case "blocked":
      return "neutral";
  }
}

export function messageStatusTone(status: MessageStatus): BadgeTone {
  switch (status) {
    case "held":
      return "danger";
    case "blocked":
      return "warning";
    case "failed":
      return "warning";
    case "sent":
    case "delivered":
      return "success";
  }
}

export function threadKindLabel(kind: ThreadKind): string {
  return kind === "owner_shadow" ? "Owner and shadow" : "Shadow to shadow";
}

export function disclosureStateLabel(state: "labeled" | "acknowledged"): string {
  return state === "labeled" ? "Disclosure labels shown" : "Disclosure acknowledged";
}
