/**
 * Launch-locale copy for Screen 27 (branding.md → Internationalization, FEAT-012).
 *
 * The screen keeps its catalog beside the route it serves, so the text-expansion allowance and the
 * en-US fallback have one home. Sentences are whole keys, never concatenated fragments.
 */
export const digestCopy = {
  title: "Your digest",
  back: "Back to home",
  intro: "What your shadow did since the last digest.",
  loading: "Loading your digest",
  period: {
    label: "Period",
    built: (when: string) => `Built ${when}`,
  },
  categories: {
    pending_approval: "Waiting on you",
    resolved_thread: "Resolved conversations",
    executed_action: "Completed actions",
    unfinished: "Unfinished",
  },
  group: {
    count: (count: number) => (count === 1 ? "1 item" : `${count} items`),
    collapseHint: "Open a category to see every item.",
  },
  threadStatus: {
    active: "In progress",
    paused: "Paused",
    closed: "Closed",
  },
  actionStatus: {
    proposed: "Pending",
    approved: "Approved",
    authenticating: "Authenticating",
    executed: "Executed",
    denied: "Denied",
    failed: "Failed",
    undone: "Undone",
    cancelled: "Cancelled",
  },
  services: {
    email: "Email",
    calendar: "Calendar",
    stripe: "Stripe",
    none: "No service",
  },
  rows: {
    ownShadow: "Your shadow",
    unknownThread: "A conversation",
    unavailable: "No longer available",
    unavailableBody: "The conversation or action behind this item is gone. Nothing opens.",
    waited: (duration: string) => `Waiting ${duration}`,
    stale: "Waiting over a day",
    failedResult: (reason: string) => `Failed: ${reason}`,
    actionResult: (service: string, result: string) => `${service} · ${result}`,
    openThread: (name: string, status: string) =>
      `Open conversation with ${name}. ${status}.`,
    openThreadFallback: "Open the conversation.",
    openAction: (result: string, description: string) =>
      `Open action. ${result}. ${description}`,
  },
  held: {
    title: "Your digest is waiting for your quiet hours to end.",
    body: (time: string) =>
      `Delivery resumes at ${time}. Every item below is ready to read now.`,
    bodyNoTime:
      "Delivery resumes when your quiet hours end. Every item below is ready to read now.",
  },
  empty: {
    title: "No digest has arrived yet.",
    body: (time: string) => `Your first digest arrives around ${time}.`,
    bodyNoTime: "Your first digest arrives at your chosen hour.",
    disabledTitle: "Your digest is off.",
    disabledBody: "Notification settings can turn it back on.",
    action: "Notification settings",
  },
  emptyDay: {
    title: "Nothing needed your shadow in this period.",
    body: "No digest was built, so no notification was sent. Your last digest is below.",
  },
  failed: {
    title: "Your digest could not be built.",
    body: "No partial digest was sent. Retry to rebuild it.",
    retry: "Retry digest",
    pending: "Rebuilding your digest",
    retryError: "The digest could not be rebuilt. Try again in a moment.",
    conflict: "This digest no longer needs a retry. Reload the page to see its current state.",
    sessionEnded: "Your session ended. Sign in again to retry the digest.",
    forbidden: "This digest cannot be rebuilt for this account.",
    rateLimited: "That was too fast. Wait a moment and try again.",
    offline: "Reconnect before retrying the digest.",
    actionLog: "Open the full action log",
  },
  error: {
    title: "Your digest could not load.",
    body: "Check your connection and try again.",
    retry: "Try again",
  },
  earlier: {
    heading: "Earlier digests",
    latest: "Back to the latest digest",
    count: (count: number) => (count === 1 ? "1 earlier digest" : `${count} earlier digests`),
    selected: "Showing this digest",
    open: (day: string) => `Open the digest from ${day}`,
    built: (when: string) => `Built ${when}`,
  },
  actionLog: "Open the full action log",
  offline: {
    title: "You're offline",
    body: "Showing the last digest you loaded. It may be out of date.",
  },
} as const;
