import Link from "next/link";
import type { ReactNode } from "react";

import { cx } from "../../lib/cn";

export interface InlineLinkProps {
  href: string;
  children: ReactNode;
  className?: string;
}

/** Text link on the token focus ring; used for breadcrumbs, retry, and recovery. */
export function InlineLink({ href, children, className }: InlineLinkProps) {
  return (
    <Link
      href={href}
      className={cx(
        "rounded-sm font-body text-label text-dusk-700 underline underline-offset-2 hover:text-dusk-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500",
        className,
      )}
    >
      {children}
    </Link>
  );
}
