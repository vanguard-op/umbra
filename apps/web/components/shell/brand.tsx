import Link from "next/link";
import type { ReactNode } from "react";

import { cx } from "@/lib/cn";
import { focusRing } from "@/components/primitives/focus";

export interface BrandMarkProps {
  /** Optical size; the mark stays on its own square canvas. */
  readonly size?: "sm" | "md";
  readonly className?: string;
  /** Present when the mark stands alone and needs a name. */
  readonly label?: string;
}

/**
 * The brand mark. It reproduces `public/brand/master.svg` with `currentColor` so the same drawing
 * follows the active theme; the asset remains the geometry's source.
 */
export function BrandMark({ size = "md", className, label }: BrandMarkProps) {
  return (
    <svg
      viewBox="0 0 1024 1024"
      fill="currentColor"
      focusable="false"
      className={cx(size === "sm" ? "size-5" : "size-6", "shrink-0", className)}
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

export interface BrandProps {
  readonly name: string;
  /** Accessible name for a linked mark; the link falls back to the wordmark's text. */
  readonly homeLabel?: string;
  readonly href?: string;
  readonly className?: string;
  readonly wordmarkClassName?: string;
  readonly markClassName?: string;
}

function BrandContent({
  name,
  wordmarkClassName,
  markClassName,
}: Pick<BrandProps, "name" | "wordmarkClassName" | "markClassName">): ReactNode {
  return (
    <>
      <BrandMark className={cx("text-dusk-700", markClassName)} />
      <span className={cx("font-display text-heading-2 text-text-primary", wordmarkClassName)}>
        {name}
      </span>
    </>
  );
}

/** Wordmark and mark together; a link when the chrome allows leaving the current step. */
export function Brand({
  name,
  homeLabel,
  href,
  className,
  wordmarkClassName,
  markClassName,
}: BrandProps) {
  const classes = cx("inline-flex min-h-button-height items-center gap-2", focusRing, className);
  const content = (
    <BrandContent name={name} wordmarkClassName={wordmarkClassName} markClassName={markClassName} />
  );

  if (href === undefined) {
    return <span className={classes}>{content}</span>;
  }

  return (
    <Link
      href={href}
      {...(homeLabel === undefined ? {} : { "aria-label": homeLabel })}
      className={classes}
    >
      {content}
    </Link>
  );
}
