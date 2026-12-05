/**
 * Launch-locale copy for Screens 12, 13, 17, and the Phase 1 slice of 18
 * (branding.md → Internationalization).
 *
 * The shared `lib/messages` catalog belongs to the web-core task, so this screen group keeps its own
 * catalog inside the route folder it owns. Strings stay here rather than in JSX so the locale
 * fallback and the text-expansion allowance keep one home per screen.
 */
export const settingsCopy = {
  title: "Settings",
  back: "Back to home",
  intro: "Your name, your language, and the controls around your shadow.",
  profile: {
    heading: "Your profile",
    intro: "Friends see your name. Your shadow follows your language and time zone.",
    displayName: "Display name",
    displayNameHint: "The name friends see.",
    displayNameError: "Enter the name friends should see.",
    email: "Email",
    emailHint: "Used to sign in. Contact support to change it.",
    locale: "Language",
    timeZone: "Time zone",
    timeZoneHint: "Digests and quiet hours follow this zone.",
    save: "Save profile",
    saving: "Saving profile",
    saved: "Profile saved.",
    invalid: "Check the highlighted fields and try again.",
    error: "Your profile could not be saved.",
    retry: "Try again",
  },
  controls: {
    heading: "Controls",
    policy: {
      title: "Policy",
      body: "Set what your shadow may decide, for everyone or one relationship.",
      action: "Open policy",
    },
    memory: {
      title: "Shadow memory",
      body: "Read, correct, and remove what your shadow remembers about you.",
      action: "Open memory",
    },
    privacy: {
      title: "Privacy and data",
      action: "Review your data controls",
    },
  },
  privacy: {
    heading: "Privacy and data",
    intro:
      "Your shadow remembers only what you confirm, and you can review or remove any of it in Shadow memory. Your account and profile stay private to you.",
    analyticsLabel: "Share anonymous product analytics",
    analyticsBody:
      "Usage counts show us which screens fail. They never include your name, email, messages, or memories.",
    analyticsSaved: "Analytics preference saved for this browser.",
    deleteLabel: "Delete my account",
    deleteBody:
      "Deletion removes your account, profile, and registered passkeys. Messages and audit records follow the retention schedule.",
    deleteDialogTitle: "Delete your account?",
    deleteDialogBody:
      "Your account stops working right away. Data that must be kept for safety or law is retained under the published schedule, and the rest is deleted within 30 days.",
    deleteCancel: "Keep my account",
    deleteConfirm: "Delete account",
    deleting: "Deleting account",
    deleteError: "Your account could not be deleted.",
  },
  signOut: {
    label: "Sign out",
    hint: "You will need your passkey or a one-time email code to sign back in.",
  },
  loading: "Loading settings",
  offline: {
    title: "You're offline",
    body: "Showing the values from your last visit. Changes cannot save until you reconnect.",
  },
  loadError: {
    title: "Settings could not load.",
    body: "Check your connection and try again.",
    retry: "Try again",
  },
  sessionEnded: "Your session ended. Sign in again to continue.",
} as const;

export const policyCopy = {
  title: "Policy",
  back: "Back to settings",
  intro: "What your shadow may do, and the rules that narrow it.",
  defaults: {
    heading: "When no rule matches",
    body: "These decisions apply wherever you have not set a rule. When two rules match, the more specific one wins.",
    caption: "Default decision",
  },
  filterLabel: "Filter rules by action",
  filterAll: "All",
  addRule: "Add rule",
  rulesHeading: "Your rules",
  empty: {
    title: "No rules yet.",
    body: "Only the defaults above apply. Add a rule to narrow one action or one relationship.",
    action: "Add rule",
  },
  filteredEmpty: {
    title: "No rules for this action.",
    body: "Try another action, or add a rule for this one.",
    action: "Show all rules",
  },
  errors: {
    title: "Policy could not load.",
    body: "Check your connection and try again.",
    retry: "Try again",
  },
  loading: "Loading policy",
  offline: {
    title: "You're offline",
    body: "Showing the rules from your last visit. Editing resumes when you reconnect.",
  },
  row: {
    spend: (amount: string) => `Up to ${amount}`,
    quiet: (window: string) => `Quiet hours ${window}`,
    noWindow: "No quiet hours",
    open: (summary: string) => `Edit rule: ${summary}`,
    scopeMissing: "Removed friend or group",
  },
} as const;

export const ruleEditorCopy = {
  newTitle: "New rule",
  editTitle: "Edit rule",
  back: "Back to policy",
  intro: "Choose who the rule applies to, the action it covers, and what your shadow may do.",
  summaryLabel: "Rule summary",
  scope: {
    label: "Applies to",
    options: {
      global: "Everyone",
      category: "This action only",
      relationship: "A friend",
      group: "A group",
    },
    friendOption: (name: string) => `Friend — ${name}`,
    groupOption: (name: string) => `Group — ${name}`,
    removedOption: "Removed friend or group",
  },
  category: {
    label: "Action",
    placeholder: "Choose an action",
  },
  decision: {
    legend: "Decision",
    allow: "Allow",
    allowBody: "Act without asking you.",
    ask: "Ask me first",
    askBody: "Create an approval before anything happens.",
    block: "Block",
    blockBody: "Refuse the action and explain the boundary.",
  },
  spend: {
    label: "Spend limit (cents)",
    hint: "Applies to purchases. Leave blank for no limit.",
    error: "Enter a whole number of cents, or leave it blank.",
    removeHint: "This rule has a limit. Enter a new limit, or delete the rule to remove it.",
  },
  quiet: {
    heading: "Quiet hours",
    intro: "Shadow contact with you is held during this window.",
    start: "Start",
    end: "End",
    timeZone: (zone: string) => `Times use your time zone (${zone}).`,
    notSet: "No quiet window applies.",
    equal: "Start and end match, so no quiet window applies.",
    overnight: "This window runs overnight and ends the next day.",
    daytime: "This window starts and ends on the same day.",
    invalid: "Enter both times, or leave both empty.",
    malformed: "Enter a time as HH:MM.",
  },
  save: "Save rule",
  saving: "Saving rule",
  saved: "Rule saved.",
  delete: "Delete rule",
  deleteDialog: {
    title: "Delete this rule?",
    body: (scope: string, category: string) =>
      `The broader rule or the default takes over for ${category} at ${scope}.`,
    cancel: "Keep rule",
    confirm: "Delete rule",
  },
  deleting: "Deleting rule",
  conflict: {
    title: "A more specific rule wins.",
    body: (other: string, category: string) =>
      `${other} is more specific for ${category}. This rule still applies everywhere that one does not.`,
  },
  conflictOnSave: {
    title: "A rule already covers this scope.",
    body: "Change the action or the scope, then save again.",
  },
  errors: {
    saveTitle: "The rule could not be saved.",
    saveBody: "Check your connection and try again.",
    deleteTitle: "The rule could not be deleted.",
    loadTitle: "This rule could not load.",
    loadBody: "Go back to Policy and try again.",
    missingTitle: "This rule no longer exists.",
    missingBody: "It may have been deleted from another tab.",
    invalid: "Check the highlighted fields and try again.",
    retry: "Try again",
  },
  loading: "Loading rule",
  summary: {
    scopeGlobal: "Everyone",
    scopeCategory: (category: string) => `${category} everywhere`,
    scopeFriend: (name: string) => `Your friend ${name}`,
    scopeGroup: (name: string) => `The group ${name}`,
    choose: "Choose an action to see the rule.",
    decision: (decision: string, category: string) => `${decision} for ${category}`,
    spend: (amount: string) => `up to ${amount}`,
    quiet: (window: string) => `Quiet hours ${window}`,
    quietInvalid: "Quiet hours incomplete",
    noWindow: "No quiet hours",
  },
} as const;

export const memoryCopy = {
  title: "Shadow memory",
  back: "Back to settings",
  intro:
    "What your shadow carries between conversations. Correct anything that is wrong, or remove what you no longer want it to use.",
  add: "Add memory",
  addTitle: "Add a memory",
  editTitle: "Edit memory",
  rowOpen: (kind: string) => `Edit memory: ${kind}`,
  source: "From a conversation",
  sourceRemoved: "No source conversation is linked.",
  updated: (when: string) => `Updated ${when}`,
  kindLabel: "Kind",
  contentLabel: "Memory",
  contentHint: "A short statement your shadow can use later.",
  contentError: "Enter what your shadow should remember.",
  longError: "Shorten this to 500 characters or fewer.",
  count: (length: number) => `${length} of 500 characters`,
  save: "Save memory",
  saving: "Saving memory",
  saved: "Memory saved.",
  deleted: "Memory deleted.",
  cancel: "Cancel",
  delete: "Delete memory",
  deleteDialog: {
    title: "Delete this memory?",
    body: "Your shadow stops using it right away, and it leaves retrieval within seven days.",
    cancel: "Keep memory",
    confirm: "Delete memory",
  },
  deleting: "Deleting memory",
  empty: {
    title: "Your shadow has no memory yet.",
    body: "When you tell it something worth keeping, it will appear here for you to review.",
    action: "Add a memory",
  },
  errors: {
    title: "Memory could not load.",
    body: "Check your connection and try again.",
    retry: "Try again",
    save: "The memory could not be saved.",
    delete: "The memory could not be deleted.",
    invalid: "Check the memory text and try again.",
  },
  loading: "Loading memory",
  offline: {
    title: "You're offline",
    body: "Showing the memories from your last visit. Editing resumes when you reconnect.",
  },
} as const;
