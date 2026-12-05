/**
 * Copy for the public invite consent route (Flow 2; Screens 10 and 11 share its wording).
 *
 * This route is the one the shared link opens, so its words must stand on their own for a visitor
 * who has never heard of Umbra. It never asks for anything before naming the inviter and explaining
 * that the sender's shadow is an agent.
 */
export const consentRouteCopy = {
  eyebrow: "Invitation",
  signedOut: {
    title: (name: string) => `${name} invited you to Umbra.`,
    body: "Umbra lets two people's shadows talk only when both agree. Create an account or sign in, then choose what your shadow may share.",
    action: "Continue",
    note: "You'll come back to this page to decide.",
  },
  own: {
    title: "This is your own invitation.",
    body: "Send the link to the person you want to invite. You cannot accept it for them.",
    action: "Manage invitations",
    switch: "Use a different account",
  },
  consent: {
    title: (name: string) => `Connect with ${name}?`,
    body: "Choose how much your shadow may share with theirs. You can change or stop this at any time in Friends.",
    legend: "What your shadow may share",
    details: "What this allows",
    accept: "Accept invitation",
    decline: "Decline",
    signedInAs: (name: string) => `Signed in as ${name}.`,
    switch: "Use a different account",
  },
  invalid: {
    title: "This invitation is no longer available.",
    body: "It may have been used already, or it has expired. Ask your friend for a fresh link.",
    action: "Go to Umbra",
  },
  error: {
    title: "The invitation could not load.",
    body: "Check your connection and try again.",
    retry: "Try again",
  },
  loading: "Loading invitation",
  offline: {
    title: "You're offline",
    body: "You can choose a scope now, but the invitation is only accepted when you reconnect.",
  },
  actionErrors: {
    session: "Sign in again to accept this invitation.",
    offline: "You're offline. Try again when you reconnect.",
    forbidden: "This invitation cannot be used by your account.",
    conflict: "This invitation was already used or has expired.",
    expired: "This invitation was already used or has expired.",
    invalid: "Something about this invitation was not valid.",
    unavailable: "The service is busy. Try again in a moment.",
    error: "The invitation could not be resolved. Try again.",
  },
} as const;
