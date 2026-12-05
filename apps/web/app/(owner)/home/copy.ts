/**
 * Launch-locale copy for Screens 6 and 7 (branding.md → Internationalization).
 *
 * The shared `lib/messages` catalog belongs to the web core task, so these screens keep their own
 * catalog inside the route folder they own. Strings stay here rather than in JSX so the
 * text-expansion allowance and the locale fallback keep one home per screen.
 */
export const homeCopy = {
  greeting: (name: string | undefined) =>
    name === undefined ? "Welcome back" : `Welcome back, ${name}`,
  subtitle: "Here is what needs you now.",
  invite: "Invite a friend",
  decision: {
    label: "Needs your decision",
    expires: (when: string) => `Expires ${when}`,
    review: (count: number) =>
      count > 1 ? `Review approvals (${count})` : "Review approvals",
    detail: "Open the conversation to review the details.",
  },
  threads: {
    heading: "Active threads",
    all: "All conversations",
    empty: "No conversation in the last seven days.",
    friends: "See your friends",
  },
  empty: {
    title: "Nothing needs you yet.",
    body: "When your shadow starts a conversation, it will show up here.",
    action: "Invite a friend",
  },
  errors: {
    approvalsTitle: "Approvals could not load.",
    threadsTitle: "Active threads could not load.",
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
    noMessage: "No messages yet.",
    unknownTime: "No activity yet",
    open: (name: string, action: string) =>
      `Open conversation with ${name}. ${action}.`,
    openFallback: (action: string) => `Open conversation. ${action}.`,
    status: {
      waiting: "Waiting on you",
      paused: "Paused",
      closed: "Closed",
      active: "In progress",
    },
  },
} as const;

export const conversationsCopy = {
  title: "Conversations",
  subtitle: "Every conversation your shadow is part of, in one place.",
  searchLabel: "Search conversations",
  searchPlaceholder: "Search by friend or message",
  searchAction: "Search",
  filtersLabel: "Filter conversations",
  tabs: {
    active: "Active",
    waiting: "Waiting",
    closed: "Closed",
  },
  empty: {
    title: "No conversations yet.",
    body: "Your shadow will open one when a friend connects.",
    action: "Find friends",
    illustrationAlt: "Two blank message cards with an empty gap between them",
  },
  noMatch: {
    title: "No conversation matches.",
    body: "Try a different search or filter.",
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
    noMessage: "No messages yet.",
    unknownTime: "No activity yet",
    open: (name: string, action: string) =>
      `Open conversation with ${name}. ${action}.`,
    openFallback: (action: string) => `Open conversation. ${action}.`,
    status: {
      waiting: "Waiting on you",
      paused: "Paused",
      closed: "Closed",
      active: "In progress",
    },
  },
} as const;
