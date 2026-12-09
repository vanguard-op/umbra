/**
 * Launch-locale copy for Screens 9, 10, and 11 (branding.md → Internationalization).
 *
 * The shared `lib/messages` catalog belongs to the web core task, so the friend area keeps its own
 * catalog inside the route folder it owns. Strings stay here rather than in JSX so the text-expansion
 * allowance and the locale fallback keep one home per screen.
 *
 * The consent disclosure is shared with the public invite consent route (Flow 2) so both places say
 * exactly the same thing about what a shadow may share and how to stop it.
 */

export type ConsentChoice = "none" | "one_time" | "persistent";

export const consentChoiceCopy: Readonly<
  Record<ConsentChoice, { label: string; description: string }>
> = {
  one_time: {
    label: "Just this once",
    description: "One conversation between your shadows. A second one needs a new decision.",
  },
  persistent: {
    label: "Until I withdraw",
    description: "Your shadows can keep talking until you change this in Friends.",
  },
  none: {
    label: "No shadow contact",
    description: "You connect as friends, but your shadows stay apart.",
  },
};

export const consentDetailsCopy = {
  title: "What shadow contact allows",
  intro:
    "A shadow is an automated agent that speaks for its owner. Your friend's shadow can message your shadow, and your shadow can answer for you.",
  allowedHeading: "What it may ask about",
  allowed: [
    "Times that work for you, and plans you might join.",
    "The preferences you have already shared with your shadow.",
    "Short updates about a plan the two of you are arranging.",
  ],
  limitsHeading: "What it will not do",
  limits:
    "It will not speak as you, share your memories, or reach anyone else. Every message it sends is labelled as an agent acting for your friend.",
  stopHeading: "How to stop it",
  stop:
    "Change the consent on this friendship, or withdraw the friendship, and no new conversation can start. Conversations already open become read-only.",
  close: "Close",
} as const;

export const friendsCopy = {
  title: "Friends",
  subtitle: "The people your shadow can reach, and what you have allowed.",
  invite: "Invite a friend",
  requests: {
    label: "Friend requests",
    pending: (count: number) =>
      count === 1 ? "1 request pending" : `${count} requests pending`,
    none: "Nothing pending",
    action: "Review requests",
    actionCount: (count: number) =>
      count === 1 ? "Review 1 request" : `Review ${count} requests`,
  },
  listHeading: "Your friends",
  count: (count: number) =>
    count === 1 ? "1 connection" : `${count} connections`,
  connectedSince: (date: string) => `Connected ${date}`,
  groups: {
    heading: "Groups",
    hint: "One policy for several friends at a time.",
    empty: "No groups yet. A group lets one policy rule cover several friends.",
    create: "Create group",
    manage: "Manage groups",
    count: (count: number) => (count === 0 ? "No members" : count === 1 ? "1 member" : `${count} members`),
    open: (name: string) => `Open ${name}`,
  },
  consent: {
    none: "No shadow contact",
    one_time: "One-time consent",
    persistent: "Persistent consent",
  },
  consentDetail: {
    none: "The friendship stays human. No shadow messages.",
    one_time: "One conversation between shadows.",
    persistent: "Shadows keep talking until you withdraw.",
  },
  consentSheet: {
    menu: "Change consent",
    title: (name: string) => `Shadow contact with ${name}`,
    body: "You granted this consent, so you can change it here. Your friend sees the same scope.",
    legend: "What your shadow may share",
    options: {
      one_time: {
        label: "Just this once",
        description: "One conversation between your shadows. A second one needs a new decision.",
      },
      persistent: {
        label: "Until I withdraw",
        description: "Your shadows can keep talking until you change it.",
      },
      none: {
        label: "No shadow contact",
        description:
          "No shadow messages in either direction. Any open conversation closes and becomes read-only.",
      },
    },
    save: "Save consent",
    saving: "Saving consent",
    cancel: "Keep current scope",
    saved: "Consent saved. You and your friend see the same scope.",
    savedNone: "Shadow contact is off. Open conversations are read-only now.",
    saveError: "The consent did not save. Nothing changed.",
    offline: "Connect to change consent.",
  },
  voice: {
    menu: "Voice",
    title: (name: string) => `Voice for ${name}`,
    body: (name: string) =>
      `Replies to ${name} use this voice. Your shadow voice stays as it is.`,
    inheritBody: (name: string) =>
      `Your shadow uses your own voice with ${name} until you save one for them.`,
    inheritNote: (preset: string) =>
      `Saving sets a voice for this friend only. Until then they hear your own ${preset} voice.`,
    save: "Save voice",
    saving: "Saving voice",
    useDefault: "Use my default",
    cancel: "Close",
    saved: (name: string, preset: string) => `${name} now hears your ${preset} voice.`,
    removed: (name: string) => `${name} is back to your shadow voice.`,
    saveError: "The voice did not save. Nothing changed.",
    forbidden: "The voice cannot change while this friendship is blocked or ended.",
    offline: "Connect to change the voice for this friend.",
  },
  remove: {
    menu: "Remove friend",
    title: (name: string) => `Remove ${name}?`,
    body: "This ends the friendship for both of you, and their shadow stops contacting yours. Every open conversation becomes read-only, and reconnecting takes a new request or invite. They are not told you removed them.",
    confirm: "Remove friend",
    cancel: "Keep friend",
    done: (name: string) => `You removed ${name}. Your conversations are read-only.`,
    error: "The friend could not be removed. Nothing changed.",
  },
  block: {
    menuLabel: (name: string) => `Options for ${name}`,
    block: "Block",
    unblock: "Unblock",
    blockedBadge: "Blocked",
    blockedDetail: (date: string) => `Blocked ${date}`,
    unavailableBadge: "No shadow contact",
    unavailableNote: "This contact is unavailable.",
    dialogTitle: (name: string) => `Block ${name}?`,
    dialogBody:
      "Their shadow will stop contacting you and any open conversation becomes read-only. You can unblock them later.",
    confirm: "Block",
    cancel: "Cancel",
    blocked: (name: string) => `You blocked ${name}.`,
    unblocked: (name: string) => `You unblocked ${name}. Consent stays off until you grant it again.`,
    blockError: "The block could not be saved. Nothing changed.",
    unblockError: "The unblock could not be saved. Try again.",
  },
  empty: {
    title: "No friends yet.",
    body: "Invite someone you know. They decide whether their shadow may speak with yours.",
    action: "Invite a friend",
    illustrationAlt: "A blank contact card with an empty photo frame",
  },
  errors: {
    friendsTitle: "Your friends could not load.",
    groupsTitle: "Your groups could not load.",
    body: "Check your connection and try again.",
    retry: "Try again",
  },
  loading: "Loading your friends",
  offline: {
    title: "You're offline",
    body: "Showing the list you last loaded. It may be out of date.",
  },
} as const;

export const requestsCopy = {
  title: "Friend requests",
  subtitle: "Choose what a friend's shadow may do before you connect.",
  back: "Back to friends",
  incoming: (name: string) => `${name} wants to connect.`,
  incomingBody: "Their shadow could speak with yours, but only at the level you choose.",
  outgoing: (name: string) => `Waiting for ${name}.`,
  outgoingBody: "They will decide whether their shadow may speak with yours.",
  outgoingBadge: "Waiting",
  outgoingHeading: "Waiting for them",
  incomingBadge: "Needs your decision",
  consentLegend: "What your shadow may share",
  accept: {
    one_time: "Accept with one conversation",
    persistent: "Accept with ongoing contact",
    none: "Accept without shadow contact",
  },
  decline: "Decline",
  detailsTrigger: "What this allows",
  empty: {
    title: "No requests waiting.",
    body: "When someone asks to connect, their request appears here.",
    action: "Back to friends",
  },
  loading: "Loading friend requests",
  errors: {
    title: "Requests could not load.",
    body: "Check your connection and try again.",
    retry: "Try again",
  },
  offline: {
    title: "You're offline",
    body: "Showing the last request you loaded. You can decide when you reconnect.",
  },
  resolved: {
    title: "You're connected.",
    body: "The invitation is used and the link no longer works. The friendship is in your friends list.",
    action: "See your friends",
  },
  closed: {
    title: "Request closed.",
    body: "The invitation is used and no new request was created. Your friend sees only that it closed.",
    action: "Back to friends",
  },
  actionErrors: {
    session: "Your session ended. Sign in again to decide.",
    offline: "You're offline. Try again when you reconnect.",
    forbidden: "This request is not available for your account.",
    conflict: "This request was already decided.",
    expired: "This request is no longer available.",
    invalid: "The choice was not valid. Try again.",
    unavailable: "The service is busy. Try again in a moment.",
    error: "The request could not be decided. Try again.",
  },
} as const;

export const inviteCopy = {
  title: "Invite a friend",
  subtitle:
    "Send a link that lets one person connect with you and choose what their shadow may share.",
  back: "Back to friends",
  linkHeading: "Your invite link",
  linkLabel: "Single-use link",
  linkPlaceholder: "Create a link to share",
  linkReady: "Share this link with one person. It stops working once they connect or after seven days.",
  creating: "Creating your link",
  noLink: "No link yet",
  copy: "Copy link",
  copied: "Link copied.",
  copyError: "The link could not be copied. Select it and copy it yourself.",
  share: "Share",
  create: "Create invite link",
  regenerate: "Create a new link",
  expired: "This link expired. Create a new one when you are ready.",
  expiredShort: "Expired",
  empty: {
    body: "Create a single-use link, then copy or share it. It works once and expires after seven days.",
  },
  shareSheet: {
    title: "Share invite",
    body: "Anyone with this link can connect with you once. It stops working after the connection or after seven days.",
    action: "Share to another app",
    unsupported: "This browser has no share sheet. Copy the link instead.",
    close: "Close",
  },
  email: {
    heading: "Or send it by email",
    field: "Their email address",
    placeholder: "name@example.com",
    action: "Send email invite",
    success: (email: string) => `Invitation sent to ${email}.`,
    invalid: "Enter a valid email address.",
  },
  recent: {
    heading: "Recent invitations",
    empty: "No invitations yet.",
    fallback: "Link invitation",
    status: {
      pending: "Waiting",
      resolved: "Accepted",
      expired: "Expired",
      revoked: "Withdrawn",
    },
    expires: (date: string) => `Expires ${date}`,
    expiredAt: (date: string) => `Expired ${date}`,
    resolvedAt: (date: string) => `Accepted ${date}`,
  },
  errors: {
    createTitle: "The link could not be created.",
    body: "Check your connection and try again.",
    recentTitle: "Recent invitations could not load.",
    retry: "Try again",
  },
  loading: "Loading invitations",
  offline: {
    title: "You're offline",
    body: "Invitations need a connection. You can still copy a link you already created.",
  },
  actionErrors: {
    session: "Your session ended. Sign in again to invite someone.",
    offline: "You're offline. Try again when you reconnect.",
    forbidden: "Invitations are not available for this account.",
    conflict: "That invitation was already used.",
    expired: "That invitation is no longer available.",
    invalid: "The invite details were not valid.",
    unavailable: "The service is busy. Try again in a moment.",
    error: "The invitation could not be created. Try again.",
  },
} as const;


export const groupsCopy = {
  title: "Groups",
  back: "Back to friends",
  intro: "Groups let one policy rule cover several friends at once.",
  create: "Create group",
  manage: "Manage groups",
  listHeading: "Your groups",
  open: (name: string) => `Open ${name}`,
  count: (count: number) => (count === 0 ? "No members" : count === 1 ? "1 member" : `${count} members`),
  empty: {
    title: "No groups yet.",
    body: "A group lets one policy rule cover several friends. Create one, then add the friends it should govern.",
    action: "Create group",
  },
  errors: {
    title: "Your groups could not load.",
    body: "Check your connection and try again.",
    retry: "Try again",
  },
  loading: "Loading your groups",
  offline: {
    title: "You're offline",
    body: "Showing the groups from your last visit. Creating a group waits until you reconnect.",
  },
  nameSheet: {
    title: "Name the group",
    intro: "You can rename it later and add friends from the group's editor.",
    field: "Group name",
    hint: "Up to 60 characters, different from your other groups.",
    count: (length: number) => `${length} of 60 characters`,
    empty: "Enter a name for the group.",
    tooLong: "Use 60 characters or fewer.",
    duplicate: (name: string) => `You already have a group named ${name}.`,
    save: "Save group",
    saving: "Saving group",
    cancel: "Cancel",
    error: "The group could not be created. Your name is still here.",
    offline: "You're offline. Reconnect to create the group.",
    retry: "Try again",
  },
} as const;

export const groupEditorCopy = {
  titleFallback: "Group",
  back: "Back to groups",
  intro: "Name the group, choose its members, and decide whether to keep it.",
  name: {
    label: "Group name",
    hint: "Up to 60 characters, different from your other groups.",
    save: "Save name",
    saving: "Saving name",
    saved: "Group name saved.",
    empty: "Enter a name for the group.",
    tooLong: "Use 60 characters or fewer.",
    duplicate: (name: string) => `You already have a group named ${name}.`,
    error: "The name could not be saved. Your change is still here.",
  },
  members: {
    heading: "Members",
    count: (count: number) => (count === 0 ? "No members" : count === 1 ? "1 member" : `${count} members`),
    connected: "Accepted friend",
    notConnected: "Not connected",
    notConnectedNote: "Their rules wait for a new friendship.",
    unknownName: "Former friend",
    removeAction: "Remove",
    remove: (name: string) => `Remove ${name}`,
    removed: (name: string) => `${name} was removed from the group.`,
    removeError: "The member could not be removed. Nothing changed.",
    empty: {
      title: "No one in this group yet.",
      body: "Its rules govern no one until you add an accepted friend.",
      action: "Add member",
    },
  },
  addSheet: {
    title: "Add a member",
    intro: "Choose an accepted friend who is not already in this group.",
    add: (name: string) => `Add ${name}`,
    adding: "Adding",
    added: (name: string) => `${name} was added to the group.`,
    empty: {
      title: "Everyone you know is already here.",
      body: "Every accepted friend is already in this group.",
    },
    dismiss: "Close",
    error: "The friend could not be added. The sheet stayed open.",
  },
  delete: {
    action: "Delete group",
    dialogTitle: (name: string) => `Delete ${name}?`,
    body: (name: string, members: number, rules: number) => {
      const membership =
        members === 1 ? "1 membership" : `${members} memberships`;
      const ruleSentence =
        rules === 0
          ? "No policy rule uses this group yet."
          : rules === 1
            ? "1 group-scoped rule is removed with it."
            : `${rules} group-scoped rules are removed with it.`;
      return `Deleting ${name} removes ${membership} and the group itself. ${ruleSentence} Those rules stop applying to the people in the group.`;
    },
    confirm: "Delete group",
    cancel: "Keep group",
    deleting: "Deleting group",
    error: "The group could not be deleted. Nothing changed.",
  },
  errors: {
    loadTitle: "This group could not load.",
    loadBody: "Check your connection and try again.",
    retry: "Try again",
    missingTitle: "This group no longer exists.",
    missingBody: "It may have been deleted from another tab.",
  },
  loading: "Loading the group",
  offline: {
    title: "You're offline",
    body: "Showing the group from your last visit. Changes save when you reconnect.",
  },
} as const;
