"use client";

import { usePathname } from "next/navigation";

/** The current section name in the console's slim utility line. */
export function ConsoleBreadcrumb() {
  const pathname = usePathname() ?? "";
  const current = pathname.startsWith("/admin/audit/")
    ? "Audit log"
    : pathname === "/admin/audit"
      ? "Audit log"
      : pathname.startsWith("/admin/reports")
        ? "Case detail"
        : "Cases";

  return (
    <nav
      aria-label="Breadcrumb"
      className="flex min-w-0 items-center gap-2 text-caption"
    >
      <a
        href="/admin"
        className="shrink-0 text-text-secondary hover:text-text-primary"
      >
        Case desk
      </a>
      <span aria-hidden="true" className="text-border">
        /
      </span>
      <span className="truncate text-text-primary">{current}</span>
    </nav>
  );
}
