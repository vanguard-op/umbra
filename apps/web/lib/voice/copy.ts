/**
 * Shared copy for the four voice choices and their preview (FEAT-013).
 *
 * The choices read the same on Settings and in a friend's voice sheet, so their labels and hints
 * live once. Each screen keeps its own heading, intro, and action copy in the route folder it owns.
 */
export const voiceOptionCopy = {
  tone: {
    legend: "Tone",
    hint: "The base your shadow writes from.",
    options: {
      plain: { label: "Plain", hint: "Everyday and direct, without flourishes." },
      warm: { label: "Warm", hint: "Friendlier wording with a little more feeling." },
      formal: { label: "Formal", hint: "Measured and precise, without slang." },
    },
  },
  formality: {
    legend: "Formality",
    hint: "How formally a reply reads.",
    options: {
      casual: { label: "Casual", hint: "Contractions and everyday phrasing." },
      neutral: { label: "Neutral", hint: "Plain, professional phrasing." },
      formal: { label: "Formal", hint: "No contractions and no slang." },
    },
  },
  replyLength: {
    legend: "Reply length",
    hint: "How long a reply runs.",
    options: {
      brief: { label: "Brief", hint: "One or two sentences." },
      balanced: { label: "Balanced", hint: "A short paragraph." },
      detailed: { label: "Detailed", hint: "Up to three short paragraphs." },
    },
  },
  emojiUse: {
    legend: "Emoji",
    hint: "How often a reply may use emoji.",
    options: {
      never: { label: "Never", hint: "No emoji at all." },
      sparing: { label: "Sparingly", hint: "At most one in a reply." },
      frequent: { label: "Often", hint: "Up to three in a reply." },
    },
  },
  preview: {
    label: "Preview",
    loading: "Writing a preview",
    generated: "Generated with your shadow's current model.",
    static: "Example reply, written for these settings. Not generated.",
    error:
      "The preview could not be generated. The example below still follows your settings.",
  },
  presetLabel: {
    plain: "Plain voice",
    warm: "Warm voice",
    formal: "Formal voice",
  },
} as const;
