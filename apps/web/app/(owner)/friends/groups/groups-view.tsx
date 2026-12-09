"use client";

/**
 * Screen 25, Friend Groups (FEAT-005, Flow 10).
 *
 * The group rows and their member counts own the screen; Create group sits with the list rather
 * than competing with it. A created group opens its editor straight away, which is the next step of
 * Flow 10. Loading is the route skeleton, and offline keeps the last groups visible while only
 * creation waits.
 */
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Alert } from "@/components/primitives/alert";
import { Badge } from "@/components/primitives/badge";
import { Button, ButtonLink } from "@/components/primitives/button";
import { EmptyState } from "@/components/primitives/empty-state";
import { Icon } from "@/components/primitives/icon";
import { focusRing } from "@/components/primitives/focus";
import { cx } from "@/lib/cn";

import { RetryButton } from "../../home/notices";
import type { CreateGroupResult } from "../action-types";
import { groupsCopy } from "../copy";
import { GroupNameDialog } from "../group-name-dialog";
import { useOnline } from "../use-online";

export interface GroupSummaryView {
  readonly id: string;
  readonly name: string;
  readonly memberCount: number;
}

export interface GroupsViewProps {
  readonly groups: readonly GroupSummaryView[];
  readonly loadError: boolean;
  readonly onCreateGroup: (input: { name: string }) => Promise<CreateGroupResult>;
}

export function GroupsView({ groups, loadError, onCreateGroup }: GroupsViewProps) {
  const router = useRouter();
  const online = useOnline();
  const [sheetOpen, setSheetOpen] = useState(false);

  return (
    <div className="flex flex-col gap-8">
      <header className="flex flex-col gap-5">
        <ButtonLink href="/friends" variant="ghost" className="w-fit pr-3">
          <Icon name="chevron-left" size="sm" />
          {groupsCopy.back}
        </ButtonLink>
        <div className="flex flex-col gap-4 desktop:flex-row desktop:items-end desktop:justify-between">
          <div className="flex flex-col gap-2">
            <h1 className="font-display text-display-2 text-text-primary">
              {groupsCopy.title}
            </h1>
            <p className="max-w-2xl text-body-lg text-text-secondary">
              {groupsCopy.intro}
            </p>
          </div>
          <Button
            onClick={() => setSheetOpen(true)}
            disabled={!online}
            className="w-fit"
          >
            {groupsCopy.create}
          </Button>
        </div>
      </header>

      {online ? null : (
        <Alert tone="warning" title={groupsCopy.offline.title}>
          {groupsCopy.offline.body}
        </Alert>
      )}

      {loadError ? (
        <Alert
          tone="error"
          title={groupsCopy.errors.title}
          action={<RetryButton label={groupsCopy.errors.retry} />}
        >
          {groupsCopy.errors.body}
        </Alert>
      ) : groups.length === 0 ? (
        <EmptyState
          title={groupsCopy.empty.title}
          body={groupsCopy.empty.body}
          headingLevel={2}
          action={
            <Button
              onClick={() => setSheetOpen(true)}
              disabled={!online}
            >
              {groupsCopy.empty.action}
            </Button>
          }
        />
      ) : (
        <section aria-labelledby="groups-list-heading" className="flex flex-col gap-2">
          <h2 id="groups-list-heading" className="text-heading-2 text-text-primary">
            {groupsCopy.listHeading}
          </h2>
          <ul className="flex flex-col border-t border-border">
            {groups.map((group) => (
              <li key={group.id}>
                <Link
                  href={`/friends/groups/${group.id}`}
                  className={cx(
                    "flex min-h-button-height items-center justify-between gap-4 border-b border-border py-4 transition-colors duration-150 motion-reduce:transition-none hover:bg-surface-secondary",
                    focusRing,
                  )}
                  aria-label={`${groupsCopy.open(group.name)} · ${groupsCopy.count(group.memberCount)}`}
                >
                  <span className="min-w-0 truncate text-label text-text-primary">
                    {group.name}
                  </span>
                  <span className="flex shrink-0 items-center gap-3">
                    <Badge tone={group.memberCount === 0 ? "neutral" : "accent"}>
                      {groupsCopy.count(group.memberCount)}
                    </Badge>
                    <Icon name="chevron-left" size="sm" className="rotate-180 text-text-secondary" />
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}

      <GroupNameDialog
        open={sheetOpen}
        onClose={() => setSheetOpen(false)}
        existing={groups}
        onCreate={onCreateGroup}
        online={online}
        onCreated={(group) => {
          setSheetOpen(false);
          router.push(`/friends/groups/${group.id}`);
        }}
      />
    </div>
  );
}
