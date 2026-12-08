import Link from "next/link";

import {
  Badge,
  ButtonLink,
  Card,
  focusRing,
} from "../../../components/primitives";
import { cx } from "../../../lib/cn";

import { homeCopy } from "./copy";
import { ShadowStartForm } from "./shadow-start-form";
import type { ShadowStartState } from "./shadow-thread-actions";

/**
 * The memory proposal the card names (Screen 6 → Your shadow card, Proposal).
 *
 * `statement` is the proposed memory text; `kindLabel` is its kind in the owner's words. The
 * card opens the conversation at the proposal itself, so the confirmation is one step away.
 */
export interface ShadowProposalView {
  readonly id: string;
  readonly kindLabel: string;
  readonly statement: string;
  readonly href: string;
}

/**
 * One of the card's three declared states (Screen 6 → Your shadow card): Start when no
 * owner-shadow conversation exists, Proposal when a proposed memory waits, and Default otherwise.
 */
export interface ShadowCardView {
  readonly shadowName: string;
  readonly threadHref: string | null;
  readonly proposal: ShadowProposalView | null;
}

export interface ShadowCardProps {
  readonly card: ShadowCardView;
  readonly onStart: (state: ShadowStartState) => Promise<ShadowStartState>;
}

/**
 * Screen 6's Your shadow card. The shadow's name leads; the proposal state adds the waiting
 * statement and its kind, and every state offers one way into the conversation.
 */
export function ShadowCard({ card, onStart }: ShadowCardProps) {
  const proposal = card.proposal;
  const state = proposal !== null ? "proposal" : card.threadHref === null ? "start" : "default";

  return (
    <section aria-labelledby="home-shadow-heading">
      <Card tone="secondary" className="flex flex-col gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <p className="font-mono text-caption text-text-secondary">
            {homeCopy.shadow.label}
          </p>
          {proposal === null ? null : (
            <Badge tone="warning">{homeCopy.shadow.proposalState}</Badge>
          )}
        </div>

        <h2 id="home-shadow-heading" className="text-heading-2 text-text-primary">
          {card.shadowName}
        </h2>

        {proposal === null ? (
          <p className="max-w-prose text-body text-text-secondary">
            {state === "start" ? homeCopy.shadow.startBody : homeCopy.shadow.defaultBody}
          </p>
        ) : (
          <div className="flex flex-col gap-2">
            <p className="max-w-prose text-body text-text-secondary">
              {homeCopy.shadow.proposalBody}
            </p>
            <div className="flex flex-wrap items-center gap-2">
              <Badge>{proposal.kindLabel}</Badge>
              <span className="text-caption text-text-secondary">
                {homeCopy.shadow.proposalNote(card.shadowName)}
              </span>
            </div>
            <Link
              href={proposal.href}
              className={cx(
                "max-w-prose rounded-sm text-body-lg text-text-primary underline-offset-4 hover:underline",
                focusRing,
              )}
            >
              {proposal.statement}
            </Link>
          </div>
        )}

        {proposal !== null ? (
          <div>
            <ButtonLink href={proposal.href}>{homeCopy.shadow.proposalAction}</ButtonLink>
          </div>
        ) : state === "start" ? (
          <ShadowStartForm action={onStart} />
        ) : (
          <div>
            <ButtonLink href={card.threadHref ?? "/home"}>
              {homeCopy.shadow.defaultAction}
            </ButtonLink>
          </div>
        )}
      </Card>
    </section>
  );
}
