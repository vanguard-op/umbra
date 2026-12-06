"use client";

import { usePathname } from "next/navigation";

import { cx } from "../../lib/cn";
import { Icon, type IconName } from "../ui/icon";

const ITEM =
  "group relative flex min-h-button-height items-center justify-center gap-3 rounded-sm border-l-2 px-3 text-label motion-safe:transition-colors desktop:justify-start";

const ACTIVE =
  "border-dusk-100 bg-dusk-700 text-dusk-100 dark:border-dusk-900 dark:bg-dusk-300 dark:text-dusk-900";

const IDLE =
  "border-transparent text-dusk-300 hover:bg-dusk-700 hover:text-dusk-100 dark:text-dusk-500 dark:hover:bg-dusk-300 dark:hover:text-dusk-900";

interface Destination {
  href: string;
  label: string;
  icon: IconName;
}

export interface ConsoleNavProps {
  canReadAudit: boolean;
}

/**
 * The console destinations inside the dusk spine. The current destination comes
 * from the pathname; the label is visible on the desktop sidebar and an
 * accessible name plus tooltip on the tablet rail. Audit is omitted when the
 * capability set cannot read it, never rendered disabled.
 */
export function ConsoleNav({ canReadAudit }: ConsoleNavProps) {
  const pathname = usePathname() ?? "";
  const onCases = pathname === "/admin" || pathname.startsWith("/admin/reports");
  const onAudit =
    pathname === "/admin/audit" || pathname.startsWith("/admin/audit/");

  const destinations: Destination[] = [
    { href: "/admin", label: "Cases", icon: "cases" },
    ...(canReadAudit
      ? [{ href: "/admin/audit", label: "Audit", icon: "audit" } as const]
      : []),
  ];

  return (
    <nav aria-label="Console">
      <ul className="flex flex-col gap-1">
        {destinations.map((destination) => {
          const current =
            destination.href === "/admin" ? onCases : onAudit;
          return (
            <li key={destination.href}>
              <a
                href={destination.href}
                aria-current={current ? "page" : undefined}
                aria-label={destination.label}
                title={destination.label}
                className={cx(ITEM, current ? ACTIVE : IDLE)}
              >
                <Icon name={destination.icon} size="lg" />
                <span className="hidden min-w-0 truncate desktop:inline">
                  {destination.label}
                </span>
              </a>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
