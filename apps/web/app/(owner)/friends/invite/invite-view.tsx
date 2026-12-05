import Link from "next/link";

import { Skeleton } from "../../../../components/primitives";
import type { components } from "../../../../lib/api/schema";

import { inviteCopy } from "../copy";

import { InviteComposer } from "./invite-composer";

type InviteViewItem = components["schemas"]["InviteView"];

export interface InviteViewProps {
  invites: readonly InviteViewItem[];
  invitesError: boolean;
  locale?: string;
}

/** Screen 11: the invite link and copy action, with email and recent invitations beneath. */
export function InviteView({ invites, invitesError, locale }: InviteViewProps) {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 pb-16 tablet:pb-0">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="font-display text-display-2">{inviteCopy.title}</h1>
          <p className="mt-1 font-body text-body text-text-secondary">{inviteCopy.subtitle}</p>
        </div>
        <Link
          href="/friends"
          className="rounded-sm px-1 font-body text-label text-dusk-700 underline-offset-4 hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500"
        >
          {inviteCopy.back}
        </Link>
      </header>

      <InviteComposer invites={invites} invitesError={invitesError} locale={locale} />
    </div>
  );
}

/** The link field takes the shape of the final card while it is being created. */
export function InviteSkeleton() {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6" aria-busy="true">
      <p role="status" className="sr-only">
        {inviteCopy.loading}
      </p>
      <div className="flex flex-col gap-2">
        <Skeleton className="h-10 w-52" />
        <Skeleton className="h-4 w-80" />
      </div>
      <Skeleton className="h-48 w-full" />
      <Skeleton className="h-32 w-full" />
    </div>
  );
}
