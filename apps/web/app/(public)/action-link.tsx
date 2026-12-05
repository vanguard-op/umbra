import Link from "next/link";
import type { ReactNode } from "react";

import { cx } from "../../lib/cn";

export type ActionLinkVariant = "primary" | "secondary" | "ghost";

const VARIANT_CLASSES: Readonly<Record<ActionLinkVariant, string>> = {
  primary: "bg-dusk-700 text-ink-100 hover:bg-dusk-900 active:bg-dusk-900",
  secondary: "bg-dusk-100 text-dusk-700 hover:bg-dusk-300 active:bg-dusk-300",
  ghost: "bg-transparent text-text-secondary hover:bg-ink-200 hover:text-text-primary",
};

export interface ActionLinkProps {
  href: string;
  variant?: ActionLinkVariant;
  fullWidth?: boolean;
  children: ReactNode;
  className?: string;
}

/**
 * A navigation control shaped by the component tokens (`branding.md` → Component Tokens).
 *
 * Navigation is a link, not a button: the browser keeps open-in-new-tab and history behaviour. The
 * rendered height, radius, and colour come from the same token utilities the Button primitive uses.
 */
export function ActionLink({
  href,
  variant = "primary",
  fullWidth = false,
  children,
  className,
}: ActionLinkProps) {
  return (
    <Link
      href={href}
      className={cx(
        "inline-flex min-h-button-height items-center justify-center gap-2 rounded-md px-5 py-3 font-body text-label font-medium transition-colors motion-reduce:transition-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500",
        VARIANT_CLASSES[variant],
        fullWidth && "w-full",
        className,
      )}
    >
      {children}
    </Link>
  );
}
