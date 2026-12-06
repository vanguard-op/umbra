import type { ReactNode } from "react";

import { Brand } from "./brand";
import { SkipLink } from "./skip-link";

export interface ConsentShellLabels {
  readonly skipToContent: string;
  readonly productName: string;
}

export interface ConsentShellProps {
  readonly labels: ConsentShellLabels;
  readonly children: ReactNode;
}

/**
 * Recipient invitation and consent chrome. It is deliberately smaller than the owner shell: the
 * visitor is not signed in, installs nothing, and sees only the task in front of them.
 */
export function ConsentShell({ labels, children }: ConsentShellProps) {
  return (
    <div className="flex min-h-svh flex-col bg-surface text-text-primary">
      <SkipLink label={labels.skipToContent} />
      <header className="mx-auto flex w-full max-w-2xl justify-center px-4 py-4 tablet:px-6">
        <Brand name={labels.productName} />
      </header>
      <main
        id="main-content"
        tabIndex={-1}
        className="mx-auto w-full max-w-xl flex-1 px-4 pb-8 focus:outline-none tablet:px-6"
      >
        {children}
      </main>
    </div>
  );
}
