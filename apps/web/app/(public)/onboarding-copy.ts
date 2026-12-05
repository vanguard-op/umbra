/**
 * Copy for the signed-out and onboarding flow (Screens 1–5).
 *
 * `branding.md` → Internationalization requires externalized strings and an en-US fallback for a
 * locale without a catalog. The shared catalog under `lib/messages` owns the shell labels; this
 * catalog is colocated with the flow because the screen task that owns these routes also owns their
 * copy. Both launch locales resolve to the same English strings until a locale-specific catalog is
 * authored.
 */

export interface OnboardingCopy {
  common: {
    skipToContent: string;
    back: string;
    support: string;
    networkError: string;
    rateLimited: string;
    serverError: string;
    retry: string;
    sessionExpired: string;
  };
  welcome: {
    name: string;
    headline: string;
    lede: string;
    createAccount: string;
    signIn: string;
    privacyNote: string;
    actionsLabel: string;
    offlineTitle: string;
    offlineBody: string;
    linkErrorTitle: string;
    linkErrorBody: string;
    linkErrorAction: string;
    nextHint: string;
    ageFloorTitle: string;
    ageFloorBody: string;
  };
  age: {
    step: string;
    stepCount: string;
    title: string;
    lede: string;
    whyTitle: string;
    whyBody: string;
    confirmation: string;
    continue: string;
    underAgeAction: string;
    underAgeTitle: string;
    underAgeBody: string;
    underAgeBack: string;
    pendingTitle: string;
    pendingBody: string;
    errorTitle: string;
    errorBody: string;
  };
  signUp: {
    step: string;
    stepCount: string;
    title: string;
    lede: string;
    emailLabel: string;
    emailPlaceholder: string;
    emailHint: string;
    invalidEmail: string;
    createAccount: string;
    createWithCode: string;
    useEmailCode: string;
    usePasskey: string;
    passkeyNote: string;
    codeLabel: string;
    codePlaceholder: string;
    codeHint: string;
    codeInvalid: string;
    sendCode: string;
    resendCode: string;
    codeSentTitle: string;
    codeSentBody: (email: string) => string;
    unsupportedNote: string;
    canceledTitle: string;
    canceledBody: string;
    errorTitle: string;
    duplicateTitle: string;
    duplicateBody: string;
    signInInstead: string;
    signInTitle: string;
    signInLede: string;
    signIn: string;
    signInWithCode: string;
    createInstead: string;
    attestationMissing: string;
    attestationAction: string;
  };
  profile: {
    step: string;
    stepCount: string;
    title: string;
    lede: string;
    nameLabel: string;
    namePlaceholder: string;
    nameCount: (count: number) => string;
    longName: string;
    longNameCount: (count: number) => string;
    photoLabel: string;
    photoHint: string;
    photoAlt: string;
    addPhoto: string;
    changePhoto: string;
    localeLabel: string;
    localeOptions: {
      enUS: string;
      enGB: string;
    };
    timeZoneLabel: string;
    timeZoneHint: string;
    continue: string;
    photoTypeError: string;
    photoSizeError: string;
    photoErrorTitle: string;
    photoErrorBody: string;
    retryPhoto: string;
    skipPhoto: string;
    saveErrorTitle: string;
    saveErrorBody: string;
    loadErrorTitle: string;
    loadErrorBody: string;
  };
  shadow: {
    step: string;
    stepCount: string;
    title: string;
    lede: string;
    illustrationAlt: string;
    nameLabel: string;
    namePlaceholder: string;
    nameCount: (count: number) => string;
    toneLabel: string;
    tones: {
      plain: { label: string; hint: string };
      warm: { label: string; hint: string };
      formal: { label: string; hint: string };
    };
    previewLabel: string;
    previewCaption: (name: string) => string;
    previewStaticNote: string;
    staticPreview: {
      plain: string;
      warm: string;
      formal: string;
    };
    previewLoading: string;
    continue: string;
    saveErrorTitle: string;
    saveErrorBody: string;
    loadErrorTitle: string;
    loadErrorBody: string;
  };
}

const enUS: OnboardingCopy = {
  common: {
    skipToContent: "Skip to content",
    back: "Back",
    support: "Contact support",
    networkError: "We couldn't reach Umbra. Check your connection and try again.",
    rateLimited: "Too many attempts just now. Wait a minute, then try again.",
    serverError: "Something went wrong on our side. Try again in a moment.",
    retry: "Try again",
    sessionExpired: "Your session expired. Refresh the page and try again.",
  },
  welcome: {
    name: "Umbra",
    headline: "Your shadow, in the room.",
    lede: "Umbra is a quiet agent that speaks for you when you're not there. It only talks to people you add, and only once they agree.",
    createAccount: "Create an account",
    signIn: "Sign in",
    privacyNote:
      "Your shadow can't contact anyone without your say-so. Every friend sees that it's an agent, and it never pretends to be you.",
    actionsLabel: "Get started",
    offlineTitle: "You're offline",
    offlineBody: "Signing in needs a connection. This page will still be here when you're back.",
    linkErrorTitle: "That link went nowhere",
    linkErrorBody: "We couldn't work out where it was meant to take you. Start again below.",
    linkErrorAction: "Start from Welcome",
    nextHint: "We'll take you back to where you were after you sign in.",
    ageFloorTitle: "Umbra is for adults",
    ageFloorBody: "We can't create an account for someone under 18. Nothing has been saved.",
  },
  age: {
    step: "Age",
    stepCount: "Step 1 of 4",
    title: "A quick check before we start",
    lede: "Umbra is built for adults. The shadow speaks in your name, so we ask everyone to confirm they are 18 or older.",
    whyTitle: "Why we ask",
    whyBody:
      "The shadow can act for you with other people. That responsibility needs an adult account, and the check is recorded once so you aren't asked again.",
    confirmation: "I'm 18 or older.",
    continue: "Continue",
    underAgeAction: "I'm under 18",
    underAgeTitle: "Umbra is for adults",
    underAgeBody: "We can't create an account for someone under 18. Nothing has been saved.",
    underAgeBack: "Back to Welcome",
    pendingTitle: "Finish confirming your age",
    pendingBody:
      "Your account exists, but it can't add friends, send messages, or let your shadow act until this is recorded.",
    errorTitle: "We couldn't record that",
    errorBody: "Check your connection and try again. If it keeps happening, contact support.",
  },
  signUp: {
    step: "Account",
    stepCount: "Step 2 of 4",
    title: "Create your account",
    lede: "Use an email address and a passkey. A passkey is your face, fingerprint, or device PIN — there's no password to remember.",
    emailLabel: "Email address",
    emailPlaceholder: "you@example.com",
    emailHint: "We'll only use it for signing in and account notices.",
    invalidEmail: "Enter a valid email address.",
    createAccount: "Create account",
    createWithCode: "Create account with a code",
    useEmailCode: "Use an email code instead",
    usePasskey: "Use a passkey instead",
    passkeyNote: "Your browser will ask for your face, fingerprint, or device PIN.",
    codeLabel: "Six-digit code",
    codePlaceholder: "123456",
    codeHint: "The code expires after ten minutes.",
    codeInvalid: "That code wasn't accepted. Check it and try again.",
    sendCode: "Send code",
    resendCode: "Send a new code",
    codeSentTitle: "Check your email",
    codeSentBody: (email) => `We sent a code to ${email}. It may take a minute to arrive.`,
    unsupportedNote:
      "This browser can't create a passkey, so we'll use a one-time email code instead.",
    canceledTitle: "That passkey didn't work",
    canceledBody: "Try again, or use a one-time email code instead.",
    errorTitle: "We couldn't finish that",
    duplicateTitle: "That email already has an account",
    duplicateBody: "Sign in instead and we'll keep everything where it is.",
    signInInstead: "Sign in instead",
    signInTitle: "Welcome back",
    signInLede: "Sign in with the passkey you set up, or use a one-time email code.",
    signIn: "Sign in",
    signInWithCode: "Sign in with a code",
    createInstead: "Create an account instead",
    attestationMissing: "Your age confirmation expired. Go back and confirm it again.",
    attestationAction: "Confirm your age again",
  },
  profile: {
    step: "Profile",
    stepCount: "Step 3 of 4",
    title: "Make it yours",
    lede: "This is how you'll appear to people you add. You can change it later.",
    nameLabel: "Display name",
    namePlaceholder: "Dana Whitfield",
    nameCount: (count) => `${count} of 80`,
    longName: "Keep your name to 80 characters or fewer.",
    longNameCount: (count) => `Keep your name to 80 characters or fewer. ${count} of 80.`,
    photoLabel: "Photo",
    photoHint: "JPEG, PNG, or WebP, up to 5 MB. You can skip this for now.",
    photoAlt: "Your profile photo",
    addPhoto: "Add a photo",
    changePhoto: "Change photo",
    localeLabel: "Language",
    localeOptions: {
      enUS: "English (United States)",
      enGB: "English (United Kingdom)",
    },
    timeZoneLabel: "Time zone",
    timeZoneHint: "Sets when your digest arrives and when quiet hours apply.",
    continue: "Continue",
    photoTypeError: "Use a JPEG, PNG, or WebP image.",
    photoSizeError: "That image is larger than 5 MB.",
    photoErrorTitle: "Your photo didn't upload",
    photoErrorBody:
      "Your name and language were saved. Try the photo again, or continue without it.",
    retryPhoto: "Try the photo again",
    skipPhoto: "Continue without a photo",
    saveErrorTitle: "We couldn't save your profile",
    saveErrorBody: "Check your connection and try again. Your entries are still here.",
    loadErrorTitle: "We couldn't load your profile",
    loadErrorBody: "Refresh the page to try again. Your account is safe.",
  },
  shadow: {
    step: "Shadow",
    stepCount: "Step 4 of 4",
    title: "Meet your shadow",
    lede: "Give it a name and a voice. It will always introduce itself as your agent.",
    illustrationAlt: "A blank name card waiting for a name.",
    nameLabel: "Shadow name",
    namePlaceholder: "Morrow",
    nameCount: (count) => `${count} of 40`,
    toneLabel: "How should it sound?",
    tones: {
      plain: { label: "Plain", hint: "Direct and short. No small talk." },
      warm: { label: "Warm", hint: "Friendly, but still brief." },
      formal: { label: "Formal", hint: "Careful and polite, with more distance." },
    },
    previewLabel: "Preview",
    previewCaption: (name) =>
      name.trim().length === 0
        ? "A sample of how your shadow might sound."
        : `A sample of how ${name.trim()} might sound.`,
    previewStaticNote: "This is a written sample, not a generated one.",
    staticPreview: {
      plain: "Dana will take a look and reply by Thursday. I'll pass on anything you need.",
      warm: "Thanks for thinking of Dana — she'll take a look and get back to you by Thursday.",
      formal: "Dana has received your message and will respond by Thursday.",
    },
    previewLoading: "Writing a preview",
    continue: "Continue to Home",
    saveErrorTitle: "We couldn't save your shadow",
    saveErrorBody: "Check your connection and try again. Your choices are still here.",
    loadErrorTitle: "We couldn't load your shadow",
    loadErrorBody: "Refresh the page to try again. Your account is safe.",
  },
};

const CATALOGS: Readonly<Record<string, OnboardingCopy>> = {
  "en-US": enUS,
  "en-GB": enUS,
};

/** Falls back to en-US for an unsupported locale, as `branding.md` declares. */
export function getOnboardingCopy(locale?: string): OnboardingCopy {
  if (locale !== undefined && Object.hasOwn(CATALOGS, locale)) {
    return CATALOGS[locale];
  }
  return enUS;
}
