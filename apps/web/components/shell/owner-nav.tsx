"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { cx } from "../../lib/cn";
import { enUS } from "../../lib/messages";

interface NavItem {
  href: string;
  label: string;
}

const ITEMS: readonly NavItem[] = [
  { href: "/home", label: enUS.navigation.home },
  { href: "/threads", label: enUS.navigation.conversations },
  { href: "/friends", label: enUS.navigation.friends },
];

const SETTINGS: NavItem = { href: "/settings", label: enUS.navigation.settings };

function isActive(pathname: string, href: string): boolean {
  return pathname === href || pathname.startsWith(`${href}/`);
}

export interface OwnerNavProps {
  /** `rail` is the tablet and desktop side rail; `bottom` is the mobile navigation bar. */
  variant: "rail" | "bottom";
}

/**
 * Owner navigation for the destinations this phase ships. It selects with `aria-current`, never
 * stacks history on a switch, and leaves Settings as a separate action on mobile where the bottom
 * bar carries only the three primary destinations.
 */
export function OwnerNav({ variant }: OwnerNavProps) {
  const pathname = usePathname();
  const items = variant === "rail" ? [...ITEMS, SETTINGS] : ITEMS;

  return (
    <nav aria-label={enUS.shell.primaryNavigation}>
      <ul
        className={cx(
          variant === "rail" ? "mt-6 flex flex-col gap-1" : "grid grid-cols-3 gap-1",
        )}
      >
        {items.map((item) => {
          const active = isActive(pathname, item.href);
          return (
            <li key={item.href}>
              <Link
                href={item.href}
                aria-current={active ? "page" : undefined}
                className={cx(
                  "flex min-h-12 items-center justify-center rounded-md px-3 py-3 font-body text-label transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500 motion-reduce:transition-none",
                  variant === "rail" ? "justify-start" : "",
                  active
                    ? "bg-dusk-100 font-medium text-dusk-900"
                    : "text-text-secondary hover:bg-ink-200 hover:text-text-primary",
                )}
              >
                {item.label}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
