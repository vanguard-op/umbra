import type { ReactNode } from "react";

import { Brand } from "./brand";
import { OwnerNavigation, type NavDestination } from "./owner-nav";
import { SkipLink } from "./skip-link";

export interface OwnerShellLabels {
  readonly skipToContent: string;
  readonly primaryNavigation: string;
  readonly productName: string;
  readonly brandHome: string;
}

export interface OwnerShellProps {
  readonly destinations: readonly NavDestination[];
  readonly labels: OwnerShellLabels;
  readonly headerIdentity: ReactNode;
  readonly railIdentity: ReactNode;
  readonly children: ReactNode;
}

/**
 * Authenticated owner shell: bottom navigation on mobile and phablet, a side rail on tablet, and a
 * persistent sidebar on desktop. The identity blocks are passed as slots so the layout can stream
 * them behind their skeletons.
 */
export function OwnerShell({
  destinations,
  labels,
  headerIdentity,
  railIdentity,
  children,
}: OwnerShellProps) {
  return (
    <div className="min-h-svh bg-surface text-text-primary">
      <SkipLink label={labels.skipToContent} />

      <div className="tablet:flex">
        <aside className="hidden border-r border-border bg-surface tablet:sticky tablet:top-0 tablet:flex tablet:h-svh tablet:w-20 tablet:flex-col tablet:justify-between desktop:w-64">
          <div className="flex flex-col gap-5 p-2 desktop:p-4">
            <div className="flex justify-center py-2 desktop:justify-start">
              <Brand
                href="/home"
                name={labels.productName}
                homeLabel={labels.brandHome}
                wordmarkClassName="hidden desktop:inline"
              />
            </div>
            <OwnerNavigation
              destinations={destinations}
              label={labels.primaryNavigation}
              variant="side"
            />
          </div>
          <div className="border-t border-border p-2 desktop:p-4">{railIdentity}</div>
        </aside>

        <div className="flex h-svh flex-col tablet:h-auto tablet:min-h-svh tablet:flex-1">
          <header className="flex shrink-0 items-center justify-between gap-4 border-b border-border bg-surface px-4 py-2 tablet:hidden">
            <Brand href="/home" name={labels.productName} homeLabel={labels.brandHome} />
            {headerIdentity}
          </header>

          <main
            id="main-content"
            tabIndex={-1}
            className="min-h-0 flex-1 overflow-y-auto focus:outline-none tablet:overflow-visible"
          >
            <div className="mx-auto w-full max-w-5xl px-4 py-6 tablet:px-6 tablet:py-7 desktop:px-8 desktop:py-8">
              {children}
            </div>
          </main>

          <OwnerNavigation
            destinations={destinations}
            label={labels.primaryNavigation}
            variant="bottom"
          />
        </div>
      </div>
    </div>
  );
}
