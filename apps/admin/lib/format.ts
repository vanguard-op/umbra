/**
 * Presentation helpers for the staff console (Screen 21; C-002).
 *
 * Labels are enumerations from the frozen entities, formatted for a quiet staff
 * tool. Times are rendered in UTC with an explicit suffix, because a reviewer
 * compares case times across regions.
 */
import type {
  HoldCategory,
  HoldStatus,
  MessageStatus,
  ReportCategory,
  ReportSource,
  ReportStatus,
  SenderType,
  ShadowStatus,
  ThreadStatus,
  UserStatus,
} from "./server/admin-api";

const REPORT_CATEGORY: Readonly<Record<ReportCategory, string>> = {
  harassment: "Harassment",
  impersonation: "Impersonation",
  sexual: "Sexual content",
  self_harm: "Self-harm",
  spam: "Spam",
  privacy: "Privacy",
  safety: "Safety",
};

const REPORT_STATUS: Readonly<Record<ReportStatus, string>> = {
  open: "Open",
  triaged: "Triaged",
  resolved: "Resolved",
  dismissed: "Dismissed",
};

const REPORT_SOURCE: Readonly<Record<ReportSource, string>> = {
  user: "Reported by a person",
  safety_check: "Safety check",
};

const HOLD_CATEGORY: Readonly<Record<HoldCategory, string>> = {
  self_harm: "Self-harm",
  violence: "Violence",
  sexual: "Sexual content involving minors",
  coercion: "Coercion",
  unclassified: "Unclassified",
};

const HOLD_STATUS: Readonly<Record<HoldStatus, string>> = {
  held: "Held",
  cleared: "Cleared",
  blocked: "Blocked",
};

const MESSAGE_STATUS: Readonly<Record<MessageStatus, string>> = {
  sent: "Sent",
  delivered: "Delivered",
  failed: "Failed",
  held: "Held for review",
  blocked: "Blocked",
};

const SENDER_TYPE: Readonly<Record<SenderType, string>> = {
  human: "Person",
  shadow: "Shadow",
  system: "System",
};

const USER_STATUS: Readonly<Record<UserStatus, string>> = {
  active: "Active",
  suspended: "Suspended",
  pending: "Pending",
  deleted: "Deleted",
};

const SHADOW_STATUS: Readonly<Record<ShadowStatus, string>> = {
  active: "Active",
  paused: "Paused",
  revoked: "Revoked",
};

const THREAD_STATUS: Readonly<Record<ThreadStatus, string>> = {
  active: "Active",
  paused: "Paused for review",
  closed: "Closed",
};

export function reportCategoryLabel(value: ReportCategory): string {
  return REPORT_CATEGORY[value];
}

export function reportStatusLabel(value: ReportStatus): string {
  return REPORT_STATUS[value];
}

export function reportSourceLabel(value: ReportSource): string {
  return REPORT_SOURCE[value];
}

export function holdCategoryLabel(value: HoldCategory): string {
  return HOLD_CATEGORY[value];
}

export function holdStatusLabel(value: HoldStatus): string {
  return HOLD_STATUS[value];
}

export function messageStatusLabel(value: MessageStatus): string {
  return MESSAGE_STATUS[value];
}

export function senderTypeLabel(value: SenderType): string {
  return SENDER_TYPE[value];
}

export function userStatusLabel(value: UserStatus): string {
  return USER_STATUS[value];
}

export function shadowStatusLabel(value: ShadowStatus): string {
  return SHADOW_STATUS[value];
}

export function threadStatusLabel(value: ThreadStatus): string {
  return THREAD_STATUS[value];
}

const DATE_TIME = new Intl.DateTimeFormat("en-GB", {
  day: "2-digit",
  month: "short",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
  timeZone: "UTC",
});

/** Renders an ISO instant in UTC with an explicit suffix. */
export function formatUtc(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return `${DATE_TIME.format(date)} UTC`;
}

/** Compact case age for the summary card: `12m`, `3h 05m`, `2d 4h`. */
export function formatAge(createdAt: string, now: Date = new Date()): string {
  const created = new Date(createdAt);
  if (Number.isNaN(created.getTime())) return "—";
  const minutes = Math.max(0, Math.floor((now.getTime() - created.getTime()) / 60_000));
  if (minutes < 1) return "<1m";
  if (minutes < 60) return `${minutes}m`;
  const hours = Math.floor(minutes / 60);
  const remainingMinutes = minutes % 60;
  if (hours < 24) {
    return remainingMinutes === 0 ? `${hours}h` : `${hours}h ${String(remainingMinutes).padStart(2, "0")}m`;
  }
  const days = Math.floor(hours / 24);
  const remainingHours = hours % 24;
  return remainingHours === 0 ? `${days}d` : `${days}d ${remainingHours}h`;
}

/** A classifier score with two decimals; an unclassified hold carries no score. */
export function formatSeverity(value: number | null): string {
  return value === null ? "No score" : value.toFixed(2);
}
