import type { ReactNode } from "react";

import { cx } from "@/lib/cn";

/**
 * Functional icon set (branding.md → Asset Style Guide → Iconography).
 *
 * The first five glyphs reproduce `public/icon-set.svg` cell for cell; the rest are drawn on the
 * same square grid, stroke, and round-cap contract. Every glyph inherits `currentColor` so a state
 * change is a recolour, never a redraw.
 */

const ICONS = {
  home: (
    <g>
      <path d="M3.5 10.5 12 3.5 20.5 10.5" />
      <path d="M5.25 9.06V18.5a2 2 0 0 0 2 2h9.5a2 2 0 0 0 2-2V9.06" />
      <path d="M10.1 20.5v-3.3a1.9 1.9 0 0 1 3.8 0v3.3" />
    </g>
  ),
  conversations: (
    <g>
      <path d="M13.5 13h4a3 3 0 0 0 3-3V6.5a3 3 0 0 0-3-3H13a3 3 0 0 0-3 3V9" />
      <path d="M6.5 9h4a3 3 0 0 1 3 3v3.5a3 3 0 0 1-3 3h-.9l-1.7 1.9-1.4-1.9H6.5a3 3 0 0 1-3-3V12a3 3 0 0 1 3-3Z" />
    </g>
  ),
  friends: (
    <g>
      <circle cx="8.75" cy="8" r="3.1" />
      <path d="M4.5 20.5c0-3.65 1.9-6.15 4.25-6.15s4.25 2.5 4.25 6.15" />
      <circle cx="16.4" cy="9.5" r="2.55" />
      <path d="M13 20.5c.8-3 2.2-5.4 3.8-5.4 1.75 0 3.2 2.3 3.5 5.4" />
    </g>
  ),
  activity: (
    <g>
      <circle cx="6.15" cy="6.5" r="1.95" />
      <circle cx="6.15" cy="12" r="1.95" />
      <circle cx="6.15" cy="17.5" r="1.95" />
      <path d="M10.3 6.5h10.2M10.3 12h10.2M10.3 17.5h10.2" />
    </g>
  ),
  settings: (
    <g>
      <path d="M3.5 6.6h2.5M12 6.6h8.5" />
      <circle cx="9" cy="6.6" r="2.2" />
      <path d="M3.5 12h8.25M17.75 12h2.75" />
      <circle cx="14.75" cy="12" r="2.2" />
      <path d="M3.5 17.4h4.25M13.75 17.4h6.75" />
      <circle cx="10.75" cy="17.4" r="2.2" />
    </g>
  ),
  menu: (
    <g>
      <path d="M4 7h16" />
      <path d="M4 12h16" />
      <path d="M4 17h16" />
    </g>
  ),
  close: (
    <g>
      <path d="M6 6l12 12" />
      <path d="M18 6 6 18" />
    </g>
  ),
  check: (
    <g>
      <path d="M5 12.5l4.5 4.5L19 7.5" />
    </g>
  ),
  "check-circle": (
    <g>
      <circle cx="12" cy="12" r="9" />
      <path d="M8 12.3l2.7 2.7 5.3-5.6" />
    </g>
  ),
  "chevron-left": (
    <g>
      <path d="M15 5l-7 7 7 7" />
    </g>
  ),
  "chevron-down": (
    <g>
      <path d="M6 9l6 6 6-6" />
    </g>
  ),
  alert: (
    <g>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7.5v5" />
      <path d="M12 16.2v.1" />
    </g>
  ),
  info: (
    <g>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 11v5.5" />
      <path d="M12 7.8v.1" />
    </g>
  ),
  search: (
    <g>
      <circle cx="10.75" cy="10.75" r="6.25" />
      <path d="M15.3 15.3 20 20" />
    </g>
  ),
  plus: (
    <g>
      <path d="M12 5v14" />
      <path d="M5 12h14" />
    </g>
  ),
  loader: (
    <g>
      <path d="M12 3a9 9 0 1 0 9 9" />
    </g>
  ),
} satisfies Record<string, ReactNode>;

export type IconName = keyof typeof ICONS;
export type IconSize = "sm" | "md" | "lg";

const SIZE_CLASSES: Record<IconSize, string> = {
  sm: "size-icon-sm",
  md: "size-icon-md",
  lg: "size-icon-lg",
};

export interface IconProps {
  readonly name: IconName;
  readonly size?: IconSize;
  /** Colour, position, or motion; size comes from `size` so two utilities never fight. */
  readonly className?: string;
  /** Present only when the icon carries meaning on its own. */
  readonly label?: string;
}

export function Icon({ name, size = "md", className, label }: IconProps) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.75}
      strokeLinecap="round"
      strokeLinejoin="round"
      focusable="false"
      className={cx(SIZE_CLASSES[size], "shrink-0", className)}
      {...(label === undefined
        ? { "aria-hidden": true }
        : { role: "img", "aria-label": label })}
    >
      {ICONS[name]}
    </svg>
  );
}
