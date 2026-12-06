"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { cx } from "@/lib/cn";

import { Icon, type IconName } from "../primitives/icon";
import { focusRing } from "../primitives/focus";

export interface NavDestination {
  readonly href: string;
  readonly label: string;
  readonly icon: IconName;
}

export type OwnerNavigationVariant = "bottom" | "side";

export interface OwnerNavigationProps {
  readonly destinations: readonly NavDestination[];
  /** Accessible name for the landmark, from the shell catalog. */
  readonly label: string;
  readonly variant: OwnerNavigationVariant;
}

function isCurrentPath(pathname: string, href: string): boolean {
  return pathname === href || pathname.startsWith(`${href}/`);
}

/**
 * Activity belongs to the owner's fixed navigation (Screens 6 and 15). The destination is added
 * here, ahead of Settings, so every owner route reaches the action log without a per-page link.
 */
const ACTIVITY_DESTINATION: NavDestination = {
  href: "/activity",
  label: "Activity",
  icon: "activity",
};

function withActivity(destinations: readonly NavDestination[]): readonly NavDestination[] {
  if (destinations.some((destination) => destination.href === ACTIVITY_DESTINATION.href)) {
    return destinations;
  }
  const settingsIndex = destinations.findIndex(
    (destination) => destination.href === "/settings",
  );
  if (settingsIndex === -1) return [...destinations, ACTIVITY_DESTINATION];
  return [
    ...destinations.slice(0, settingsIndex),
    ACTIVITY_DESTINATION,
    ...destinations.slice(settingsIndex),
  ];
}

const FOCUS_CLASSES = focusRing;

/**
 * The owner's one navigation surface, rendered once as a bottom bar and once as a side rail or
 * sidebar. CSS decides which is visible for the device class; the hidden copy leaves the
 * accessibility tree, so the landmark exists once.
 */
export function OwnerNavigation({ destinations, label, variant }: OwnerNavigationProps) {
  const pathname = usePathname();
  const items = withActivity(destinations);

  if (variant === "bottom") {
    return (
      <nav
        aria-label={label}
        className="shrink-0 border-t border-border bg-surface tablet:hidden"
      >
        <ul className="grid grid-cols-5">
          {items.map((destination) => {
            const current = isCurrentPath(pathname, destination.href);
            return (
              <li key={destination.href}>
                <Link
                  href={destination.href}
                  aria-current={current ? "page" : undefined}
                  className={cx(
                    "relative flex min-h-button-height flex-col items-center justify-center gap-1 px-1 py-1 text-caption transition-colors duration-150 motion-reduce:transition-none",
                    FOCUS_CLASSES,
                    current
                      ? "text-dusk-500"
                      : "text-text-secondary hover:text-text-primary",
                  )}
                >
                  {current ? (
                    <span
                      aria-hidden="true"
                      className="absolute inset-x-4 top-0 h-1 rounded-full bg-dusk-500"
                    />
                  ) : null}
                  <Icon name={destination.icon} size="lg" />
                  <span className="max-w-full truncate">{destination.label}</span>
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>
    );
  }

  return (
    <nav aria-label={label} className="px-2">
      <ul className="flex flex-col gap-1">
        {items.map((destination) => {
          const current = isCurrentPath(pathname, destination.href);
          return (
            <li key={destination.href}>
              <Link
                href={destination.href}
                aria-current={current ? "page" : undefined}
                aria-label={destination.label}
                title={destination.label}
                className={cx(
                  "flex min-h-button-height items-center justify-center gap-3 rounded-md px-3 text-label transition-colors duration-150 motion-reduce:transition-none desktop:justify-start",
                  FOCUS_CLASSES,
                  current
                    ? "bg-surface-secondary text-text-primary"
                    : "text-text-secondary hover:bg-surface-secondary hover:text-text-primary",
                )}
              >
                <Icon
                  name={destination.icon}
                  size="lg"
                  className={current ? "text-dusk-500" : undefined}
                />
                <span className="hidden min-w-0 truncate desktop:inline">{destination.label}</span>
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
