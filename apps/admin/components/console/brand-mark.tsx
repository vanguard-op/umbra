import { cx } from "../../lib/cn";

export interface BrandMarkProps {
  size?: "sm" | "md" | "lg";
  className?: string;
  /** Present when the mark stands alone and needs a name. */
  label?: string;
}

const SIZE_CLASSES = {
  sm: "size-icon-md",
  md: "size-icon-lg",
  lg: "size-8",
} as const;

/**
 * The brand mark, reproducing `public/brand/master.svg` with `currentColor` so
 * one drawing follows the surface it sits on. The asset stays the geometry's
 * source; the console needs the mark on both a dusk spine and a paper panel.
 */
export function BrandMark({ size = "md", className, label }: BrandMarkProps) {
  return (
    <svg
      viewBox="0 0 1024 1024"
      fill="currentColor"
      focusable="false"
      className={cx(SIZE_CLASSES[size], "shrink-0", className)}
      {...(label === undefined
        ? { "aria-hidden": true }
        : { role: "img", "aria-label": label })}
    >
      <path
        fillRule="evenodd"
        d="M184.5 512A200 200 0 1 0 584.5 512A200 200 0 1 0 184.5 512Z M439.5 512A200 200 0 1 0 839.5 512A200 200 0 1 0 439.5 512Z"
      />
    </svg>
  );
}
