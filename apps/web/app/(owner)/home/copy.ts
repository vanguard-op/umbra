/**
 * Launch-locale copy for Screens 6 and 7 (branding.md → Internationalization).
 *
 * The shared `lib/messages` catalog belongs to the web core task, so these screens keep their own
 * catalog inside the route folder they own. Strings stay here rather than in JSX so the
 * text-expansion allowance and the locale fallback keep one home per screen.
 */
export const homeCopy = {
  title: "Home",
  noCost: "No cost",
  greeting: (name: string | undefined) =>
    name === undefined ? "Welcome back" : `Welcome back, ${name}`,
  subtitle: "Here is what needs you now.",
  invite: "Invite a friend",
  decision: {
    label: "Needs your decision",
    count: (count: number) =>
      count === 1 ? "One request waiting" : `${count} requests waiting`,
    expires: (when: string) => `Expires ${when}`,
    review: (count: number) =>
      count > 1 ? `Review approvals (${count})` : "Review approvals",
    detail: "Open the conversation to review the details.",
    none: "Nothing needs your decision right now.",
    noneBody: "Your shadow will bring anything above your policy to you here.",
  },
  shadow: {
    label: "Your shadow",
    startBody:
      "Tell it something worth remembering, and it keeps it in one conversation that is just yours.",
    startAction: "Start a conversation",
    startError: "The conversation could not open. Check your connection and try again.",
    defaultBody: "Open the conversation to keep teaching it what matters to you.",
    defaultAction: "Open your conversation",
    proposalBody: "A memory is waiting for your confirmation.",
    proposalState: "Waiting for you",
    proposalNote: (name: string) => `${name} proposed this to keep.`,
    proposalAction: "Review the memory",
    fallbackName: "Your shadow",
  },
  threads: {
    heading: "Active threads",
    all: "All conversations",
    empty: "No conversation in the last seven days.",
    friends: "See your friends",
  },
  digest: {
    label: "Daily digest",
    title: "The day, summarised",
    newestBody: (when: string) => `Built ${when}`,
    heldTitle: "Your digest is waiting for your quiet hours to end.",
    heldBody: (time: string) =>
      `Delivery resumes at ${time}. Its items are ready to read now.`,
    heldBodyNoTime:
      "Delivery resumes when your quiet hours end. Its items are ready to read now.",
    failedTitle: "Your last digest could not be built.",
    failedBody: "Open the digest to try again. No partial digest was sent.",
    emptyBody: (time: string) => `Your first digest arrives around ${time}.`,
    emptyBodyNoTime: "Your first digest arrives at your chosen hour.",
    disabled: "Your digest is off. Notification settings can turn it back on.",
    open: "Open your digest",
    retry: "Open your digest to retry",
    settings: "Notification settings",
    nothingYet: "Nothing has happened yet today.",
    groups: {
      pending_approval: "Waiting on you",
      resolved_thread: "Resolved conversations",
      executed_action: "Completed actions",
      unfinished: "Unfinished",
    },
  },
  empty: {
    title: "Nothing needs you yet.",
    body: "When your shadow starts a conversation, it will show up here.",
    action: "Invite a friend",
  },
  errors: {
    approvalsTitle: "Approvals could not load.",
    shadowTitle: "Your shadow could not load.",
    threadsTitle: "Active threads could not load.",
    digestTitle: "The digest schedule could not load.",
    body: "Check your connection and try again.",
    retry: "Try again",
  },
  loading: "Loading your home",
  offline: {
    title: "You're offline",
    body: "Showing the last summary. Anything that changes waits until you reconnect.",
  },
  rows: {
    fallbackName: "A friend",
    ownShadow: "Your shadow",
    noMessage: "No messages yet.",
    unknownTime: "No activity yet",
    open: (name: string, action: string) =>
      `Open conversation with ${name}. ${action}.`,
    openDecision: (name: string, action: string, decision: string) =>
      `Open conversation with ${name}. ${action}. ${decision}`,
    openFallback: (action: string) => `Open conversation. ${action}.`,
    expires: (when: string) => `Expires ${when}`,
    status: {
      waiting: "Waiting on you",
      paused: "Paused",
      closed: "Closed",
      active: "In progress",
    },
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
} as const;

export const conversationsCopy = {
  title: "Conversations",
  subtitle: "One conversation with your shadow, and every thread it opens with a friend.",
  talkTo: (name: string) => `Talk to ${name}`,
  withFriends: "With friends",
  withFriendsEmpty: "No friend thread yet. Ask {shadow} to arrange one.",
  searchLabel: "Search conversations",
  searchPlaceholder: "Search by friend or message",
  searchClear: "Clear search",
  filtersLabel: "Filter conversations",
  tabs: {
    active: "Active",
    waiting: "Waiting",
    closed: "Closed",
  },
  count: (count: number) =>
    count === 1 ? "One conversation with a friend" : `${count} conversations with friends`,
  shadowRow: {
    label: "Your shadow",
    quiet: "All quiet",
    quietDetail: "Nothing is waiting on you.",
    waiting: "Waiting on you",
    waitingReply: (name: string) => `A reply from ${name} is waiting on you.`,
    waitingApproval: (name: string) => `An approval for ${name} is waiting on you.`,
    proposal: "Proposal",
    proposalDetail: (name: string) =>
      `A conversation with ${name} is waiting for your decision.`,
    error: "Your shadow could not load.",
    retry: "Try again",
    open: (name: string, state: string, detail: string) =>
      `Open your conversation with ${name}. ${state}. ${detail}`,
    start: (name: string) => `Start your conversation with ${name}`,
  },
  empty: {
    title: "Nothing here yet.",
    body: "Talk to {shadow} and say what you want to arrange. It can answer here or open a conversation with a friend.",
    action: (name: string) => `Talk to ${name}`,
    illustrationAlt: "Two blank message cards with an empty gap between them",
  },
  noMatch: {
    title: "No conversation matches.",
    body: "Try a different search or filter. Your shadow can still arrange a plan with a friend.",
    action: "Clear filters",
  },
  errors: {
    title: "Conversations could not load.",
    body: "Check your connection and try again.",
    retry: "Try again",
  },
  loading: "Loading conversations",
  nextPage: "Next page",
  offline: {
    title: "You're offline",
    body: "Showing the last list you loaded. It may be out of date.",
  },
  rows: {
    fallbackName: "A friend",
    ownShadow: "Your shadow",
    spawned: (name: string) => `Opened by ${name}`,
    noMessage: "No messages yet.",
    unknownTime: "No activity yet",
    open: (name: string, action: string) =>
      `Open conversation with ${name}. ${action}.`,
    openDecision: (name: string, action: string, decision: string) =>
      `Open conversation with ${name}. ${action}. ${decision}`,
    openFallback: (action: string) => `Open conversation. ${action}.`,
    expires: (when: string) => `Expires ${when}`,
    status: {
      waiting: "Waiting on you",
      paused: "Paused",
      pausedBy: (name: string) => `Paused by ${name}`,
      pausedByYou: "Paused by you",
      pausedForSafety: "Safety review",
      pausedByProvider: "Replies on hold",
      pauseCauseSeparator: " · ",
      closed: "Closed",
      active: "In progress",
    },
  },
} as const;
