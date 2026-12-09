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
    rangeLabel: "Filter by date",
    sortLabel: "Sort actions",
    status: {
      all: "All",
      waiting: "Waiting",
      executed: "Executed",
      failed: "Failed",
      undone: "Undone",
    },
    range: {
      all: "All time",
      today: "Today",
      "7d": "Last 7 days",
      "30d": "Last 30 days",
      custom: "Custom",
    },
    customLabel: "Custom date range",
    custom: {
      from: "Start date",
      to: "End date",
      apply: "Apply dates",
    },
    sort: {
      newest: "Newest first",
      oldest: "Oldest first",
    },
  },
  ranges: {
    today: "today",
    sevenDays: "in the last 7 days",
    thirtyDays: "in the last 30 days",
    between: (from: string, to: string) => `between ${from} and ${to}`,
    since: (from: string) => `from ${from} onward`,
    until: (to: string) => `up to ${to}`,
  },
  status: {
    proposed: "Pending",
    approved: "Approved",
    authenticating: "Authenticating",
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
  edited: "Edited",
  empty: {
    title: "No action has been recorded yet.",
    body: "When your shadow proposes or completes something, it shows up here.",
    action: "Back to home",
  },
  noMatch: {
    title: "No actions match these filters.",
    body: (range: string | null) =>
      range === null
        ? "Try another status or action, or return to the full log."
        : `No actions were recorded ${range}. Try a wider range, or clear the filters.`,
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
    detailsHeading: "Action details",
    category: "Action",
    service: "Service",
    risk: "Risk",
    cost: "Cost",
    executed: "Completed",
    notExecuted: "Not completed",
    created: "Proposed",
    reference: "External reference",
    referenceNone: "No external reference was recorded.",
    notCharged: "Nothing was charged",
    notChargedYet: "Not yet charged",
    pendingCharge: "Pending charge",
    pendingNote:
      "Nothing is charged until Stripe confirms the payment. If the step is abandoned or expires, the action ends with no charge.",
    authenticate: {
      heading: "Finish this payment",
      body: "Your card issuer asked Stripe to confirm this payment with strong customer authentication.",
      action: "Continue authentication",
      submitting: "Opening Stripe",
      offline: "Authentication waits until you reconnect.",
      failureTitle: "Stripe could not open the authentication step.",
      failure: {
        signedOut: "Your session ended. Sign in again to finish this payment.",
        conflict: "This payment no longer needs authentication. Reload to see its current state.",
        forbidden:
          "Your Stripe connection is unavailable. Reconnect Stripe in Connections to finish this payment.",
        notFound: "This action is no longer available.",
        rateLimited: "That was too fast. Wait a moment and try again.",
        offline: "The connection dropped. The authentication step was not opened.",
        generic: "Something went wrong. Try again.",
      },
    },
    failedPurchase: {
      title: "This purchase did not complete.",
      fallback:
        "Stripe declined the card, or the authentication step was abandoned or expired.",
    },
  },
  parameters: {
    recipient: "Recipient",
    subject: "Subject",
    message: "Message",
    event: "Event",
    startsAt: "Starts",
    endsAt: "Ends",
    participants: "Invited",
    location: "Location",
    merchant: "Merchant",
    amount: "Amount",
    dataDescription: "Data shared",
    purpose: "Purpose",
  },
  versions: {
    heading: "Version history",
    body: "You changed this action before approving it. The approved version is the one the shadow carried out.",
    proposed: "Proposed",
    approved: "Approved",
    time: "Recorded",
  },
  undo: {
    heading: "Undo",
    body: "Undoing reverses the change at the connected service and records the action as undone.",
    purchaseBody:
      "Undoing refunds the full amount to the original payment method through Stripe.",
    action: "Undo this action",
    submitting: "Undoing",
    undoneTitle: "This action has been undone.",
    undoneBody: "The change was reversed at the connected service.",
    purchaseRefundedTitle: "This purchase has been refunded in full.",
    purchaseRefundedBody:
      "Stripe returned the full amount to the original payment method.",
    failureTitle: "The action could not be undone.",
    failureBody:
      "The action is still recorded as executed. Try again, or reverse it at the connected service.",
    purchaseFailureBody:
      "The purchase is still recorded as executed. Try again, or ask the merchant about a refund.",
    notReversibleTitle: "This action cannot be undone here.",
    notReversibleBody:
      "The connected service does not allow this change to be reversed. Open the service to correct it manually.",
    notReversiblePurchaseTitle: "Stripe will not refund this payment.",
    notReversiblePurchaseBody: (merchant?: string) =>
      merchant === undefined || merchant.length === 0
        ? "Ask the merchant for a refund, or contact your card issuer about the payment. Umbra cannot reverse it here."
        : `Ask ${merchant} for a refund, or contact your card issuer about the payment. Umbra cannot reverse it here.`,
    authenticatingTitle: "The charge is waiting on authentication.",
    authenticatingBody:
      "There is nothing to undo until Stripe confirms the payment.",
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
