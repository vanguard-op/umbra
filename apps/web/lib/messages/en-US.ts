/**
 * Launch-locale strings for the owner web client (branding.md → Internationalization).
 *
 * Both launch locales share one English catalog; a locale-specific catalog replaces it per key when
 * a screen needs a different term. Copy lives here rather than in a component so the text-expansion
 * allowance and locale switch have one home.
 */
export const enUS = {
  navigation: {
    home: "Home",
    conversations: "Conversations",
    friends: "Friends",
    settings: "Settings",
  },
  shell: {
    skipToContent: "Skip to content",
    signedInAs: "Signed in as",
    primaryNavigation: "Primary",
  },
} as const;

export type Messages = typeof enUS;

const CATALOGS: Readonly<Record<string, Messages>> = {
  "en-US": enUS,
  "en-GB": enUS,
};

/** Falls back to en-US for a locale without a catalog, as branding.md declares. */
export function getMessages(locale: string | undefined): Messages {
  if (locale !== undefined && Object.hasOwn(CATALOGS, locale)) {
    return CATALOGS[locale];
  }
  return enUS;
}
