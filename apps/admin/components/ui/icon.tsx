import type { ReactNode } from "react";

import { cx } from "../../lib/cn";

/**
 * The console's small line-icon set (branding.md → Asset Style Guide →
 * Iconography): one 24-unit grid, 1.75 stroke, round caps and joins. Every
 * glyph inherits `currentColor`, so an active state is a recolour and not a
 * second drawing.
 */
const ICONS = {
  cases: (
    <g>
      <path d="M6 3.75h8.5l4 4V20.25H6a2 2 0 0 1-2-2V5.75a2 2 0 0 1 2-2Z" />
      <path d="M14.25 3.75v4.5h4.25" />
      <path d="M8 12h7M8 15.5h5" />
    </g>
  ),
  audit: (
    <g>
      <rect x="4.75" y="4.25" width="14.5" height="15.5" rx="1.5" />
      <path d="M8 9h8M8 12.5h8M8 16h4.5" />
    </g>
  ),
  signout: (
    <g>
      <path d="M14 4.75h4.25a1 1 0 0 1 1 1v12.5a1 1 0 0 1-1 1H14" />
      <path d="M9.25 8 5.25 12l4 4" />
      <path d="M5.5 12H16" />
    </g>
  ),
  "arrow-right": (
    <g>
      <path d="M4 12h15" />
      <path d="m13 6 6 6-6 6" />
    </g>
  ),
} satisfies Record<string, ReactNode>;

export type IconName = keyof typeof ICONS;
export type IconSize = "sm" | "md" | "lg";

const SIZE_CLASSES: Readonly<Record<IconSize, string>> = {
  sm: "size-icon-sm",
  md: "size-icon-md",
  lg: "size-icon-lg",
};

export interface IconProps {
  name: IconName;
  size?: IconSize;
  className?: string;
  /** Present only when the glyph carries meaning on its own. */
  label?: string;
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
