import type { ReactNode } from "react";

import { Brand } from "./brand";
import { SkipLink } from "./skip-link";

export interface PublicShellLabels {
  readonly skipToContent: string;
  readonly productName: string;
  readonly brandHome: string;
}

export interface PublicShellProps {
  readonly labels: PublicShellLabels;
  readonly children: ReactNode;
}

/** Signed-out chrome: one calm header and a content frame; no app navigation. */
export function PublicShell({ labels, children }: PublicShellProps) {
  return (
    <div className="flex min-h-svh flex-col bg-surface text-text-primary">
      <SkipLink label={labels.skipToContent} />
      <header className="mx-auto flex w-full max-w-6xl items-center px-4 py-3 tablet:px-6 desktop:px-8">
        <Brand href="/welcome" name={labels.productName} homeLabel={labels.brandHome} />
      </header>
      <main
        id="main-content"
        tabIndex={-1}
        className="mx-auto flex w-full max-w-6xl flex-1 flex-col px-4 pb-8 focus:outline-none tablet:px-6 desktop:px-8"
      >
        {children}
      </main>
    </div>
  );
}
