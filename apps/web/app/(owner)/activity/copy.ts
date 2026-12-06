/**
 * Launch-locale copy for Screens 15 and 16 (branding.md → Internationalization).
 *
 * The shared `lib/messages` catalog belongs to the foundation task, so the activity route group
 * keeps its own catalog beside the screens it serves. Strings stay here so the text-expansion
 * allowance and the en-US fallback keep one home for the two screens.
 */
export const actionLogCopy = {
  title: "Action log",
  back: "Back to home",
  intro: "Everything your shadow proposed, did, failed, or undid.",
  latestLabel: "Most recent action",
  listHeading: "Every action",
  search: {
    label: "Search actions",
    placeholder: "Description, status, or service",
    action: "Search",
  },
  filters: {
    statusLabel: "Filter by status",
    categoryLabel: "Filter by action",
    sortLabel: "Sort actions",
    status: {
      all: "All",
      waiting: "Waiting",
      executed: "Executed",
      failed: "Failed",
      undone: "Undone",
    },
    sort: {
      newest: "Newest first",
      oldest: "Oldest first",
    },
  },
  status: {
    proposed: "Pending",
    approved: "Approved",
    denied: "Denied",
    executed: "Executed",
    failed: "Failed",
    undone: "Undone",
    cancelled: "Cancelled",
  },
  risk: {
    low: "Low risk",
    medium: "Needs your check",
    high: "High risk",
  },
  categories: {
    messaging: "Messaging",
    scheduling: "Scheduling",
    purchase: "Purchase",
    data_share: "Data sharing",
  },
  services: {
    email: "Email",
    calendar: "Calendar",
    stripe: "Stripe",
    none: "No service",
  },
  noCost: "No cost",
  empty: {
    title: "No action has been recorded yet.",
    body: "When your shadow proposes or completes something, it shows up here.",
    action: "Back to home",
  },
  noMatch: {
    title: "No action matches these filters.",
    body: "Try another status or action, or return to the full log.",
    action: "Clear filters",
  },
  errors: {
    title: "Actions could not load.",
    body: "Check your connection and try again.",
    retry: "Try again",
  },
  loading: "Loading actions",
  offline: {
    title: "You're offline",
    body: "Showing the last list you loaded. It may be out of date.",
  },
  rows: {
    count: (count: number) => (count === 1 ? "One action" : `${count} actions`),
    open: (status: string, description: string) => `Open action. ${status}. ${description}`,
    nextPage: "Next page",
    backToNewest: "Back to newest",
  },
} as const;

export const actionDetailCopy = {
  title: "Action detail",
  back: "Back to action log",
  summary: {
    heading: "What happened",
    category: "Action",
    service: "Service",
    risk: "Risk",
    cost: "Cost",
    executed: "Completed",
    notExecuted: "Not completed",
    created: "Proposed",
    reference: "External reference",
    referenceNone: "No external reference was recorded.",
  },
  undo: {
    heading: "Undo",
    body: "Undoing reverses the change at the connected service and records the action as undone.",
    action: "Undo this action",
    submitting: "Undoing",
    undoneTitle: "This action has been undone.",
    undoneBody: "The change was reversed at the connected service.",
    failureTitle: "The action could not be undone.",
    failureBody:
      "The action is still recorded as executed. Try again, or reverse it at the connected service.",
    notReversibleTitle: "This action cannot be undone here.",
    notReversibleBody:
      "The connected service does not allow this change to be reversed. Open the service to correct it manually.",
    notExecutedTitle: "There is nothing to undo.",
    notExecutedBody: "Undo is only available after an action runs.",
    deniedTitle: "This action was denied.",
    deniedBody: "Nothing ran, so there is nothing to undo.",
    offline: "Undo waits until you reconnect.",
    failure: {
      signedOut: "Your session ended. Sign in again to undo this action.",
      conflict: "This action changed before the undo arrived. Reload to see its current state.",
      forbidden: "This action can no longer be undone.",
      notFound: "This action is no longer available.",
      rateLimited: "That was too fast. Wait a moment and try again.",
      offline: "The connection dropped. The undo was not sent.",
      generic: "Something went wrong. Try again.",
    },
  },
  thread: {
    open: "Open the conversation",
  },
  policy: {
    heading: "Policy and approval",
    allowedTitle: "Allowed by your policy",
    allowedBody: "No approval was needed for this action.",
    requiredTitle: "This action needed your decision",
    requiredBody: "Your policy asked you before the shadow could act.",
    noDecision: "No approval history was recorded.",
    error: "The approval history could not load.",
    historyHeading: "Approval history",
    noteLabel: "Your note",
    decidedLabel: "Decided",
    requestedLabel: "Requested",
    expiresLabel: "Expires",
    status: {
      pending: "Waiting",
      approved: "Approved",
      denied: "Denied",
      expired: "Expired",
    },
  },
  errors: {
    title: "This action could not load.",
    body: "Check your connection and try again.",
    retry: "Try again",
    notFoundTitle: "This action is not available.",
    notFoundBody: "It may have been removed, or it may belong to another account.",
    back: "Back to action log",
  },
  loading: "Loading action",
} as const;
