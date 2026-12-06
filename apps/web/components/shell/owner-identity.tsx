import Link from "next/link";

import { cx } from "@/lib/cn";
import { focusRing } from "@/components/primitives/focus";
import { Icon } from "@/components/primitives/icon";

export type OwnerIdentityVariant = "rail" | "header";

export interface OwnerIdentityProps {
  readonly name: string;
  readonly signedInAs: string;
  readonly settingsLabel: string;
  readonly variant: OwnerIdentityVariant;
}

function initialsFor(name: string): string {
  const parts = name.trim().split(/\s+/u).filter((part) => part.length > 0).slice(0, 2);
  if (parts.length === 0) return "·";
  return parts
    .map((part) => Array.from(part)[0]?.toUpperCase() ?? "")
    .join("");
}

const SETTINGS_CLASSES = cx(
  "inline-flex size-button-height shrink-0 items-center justify-center rounded-md text-text-secondary transition-colors duration-150 motion-reduce:transition-none hover:bg-surface-secondary hover:text-text-primary",
  focusRing,
);

/** Quiet identity block: a monogram, the owner's name, and one settings affordance. */
export function OwnerIdentity({
  name,
  signedInAs,
  settingsLabel,
  variant,
}: OwnerIdentityProps) {
  const monogram = (
    <span
      aria-hidden="true"
      className="flex size-6 shrink-0 items-center justify-center rounded-full bg-dusk-100 text-caption text-dusk-700"
    >
      {initialsFor(name)}
    </span>
  );

  const nameBlock = (
    <div className="min-w-0">
      <p className="text-caption text-text-secondary">{signedInAs}</p>
      <p className="truncate text-label text-text-primary">{name}</p>
    </div>
  );

  if (variant === "header") {
    return (
      <div className="flex min-w-0 items-center gap-2">
        {monogram}
        {nameBlock}
        <Link href="/settings" aria-label={settingsLabel} className={SETTINGS_CLASSES}>
          <Icon name="settings" />
        </Link>
      </div>
    );
  }

  return (
    <div className="flex flex-col items-center gap-2 desktop:flex-row desktop:justify-between desktop:gap-3">
      <div className="flex min-w-0 items-center gap-2">
        {monogram}
        <div className="hidden min-w-0 desktop:block">{nameBlock}</div>
        <span className="sr-only desktop:hidden">
          {signedInAs} {name}
        </span>
      </div>
      <Link href="/settings" aria-label={settingsLabel} className={SETTINGS_CLASSES}>
        <Icon name="settings" />
      </Link>
    </div>
  );
}

export interface OwnerIdentitySkeletonProps {
  readonly variant: OwnerIdentityVariant;
}

/** Loading shape for the identity block; the shell never swaps its width when the name arrives. */
export function OwnerIdentitySkeleton({ variant }: OwnerIdentitySkeletonProps) {
  if (variant === "header") {
    return (
      <div className="flex items-center gap-2" aria-hidden="true">
        <span className="size-6 rounded-full bg-ink-200" />
        <span className="h-4 w-24 rounded-sm bg-ink-200" />
        <span className={cx("size-button-height rounded-md bg-ink-200")} />
      </div>
    );
  }

  return (
    <div className="flex flex-col items-center gap-2 desktop:flex-row desktop:justify-between" aria-hidden="true">
      <span className="size-6 rounded-full bg-ink-200" />
      <span className="hidden h-4 w-20 rounded-sm bg-ink-200 desktop:block" />
      <span className="size-button-height rounded-md bg-ink-200" />
    </div>
  );
}
