"use client";

import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";

import { Alert, Badge, Button, Card } from "../../../../components/primitives";
import type { components } from "../../../../lib/api/schema";

import { decideFriendshipAction } from "../actions";
import type { ActionFailureCode } from "../action-types";
import { ConsentChoiceField } from "../consent-choice";
import { ConsentDetails } from "../consent-details";
import { requestsCopy, type ConsentChoice } from "../copy";
import { useOnline } from "../use-online";

type FriendshipListItem = components["schemas"]["FriendshipListItem"];

export interface RequestCardProps {
  item: FriendshipListItem;
}

/**
 * One incoming request on Screen 10.
 *
 * The consent choice owns the card and starts on one-time consent (R-003). Accept and Decline are
 * the only writes; both disable while a decision is in flight, and offline disables them with the
 * screen's notice as the reason. EVT-007 and EVT-008 are emitted by the gateway when the decision
 * lands, so the card does not re-dispatch them.
 */
export function RequestCard({ item }: RequestCardProps) {
  const [consent, setConsent] = useState<ConsentChoice>("one_time");
  const [failure, setFailure] = useState<ActionFailureCode | null>(null);
  const [deciding, startDecision] = useTransition();
  const online = useOnline();
  const router = useRouter();

  const decide = (accept: boolean) => {
    setFailure(null);
    startDecision(async () => {
      try {
        const result = await decideFriendshipAction({
          friendshipId: item.friendship.id,
          accept,
          shadowConsent: consent,
        });
        if (result.ok || result.code === "conflict") {
          router.refresh();
          return;
        }
        setFailure(result.code);
      } catch {
        setFailure("error");
      }
    });
  };

  const disabled = deciding || !online;

  return (
    <li>
      <Card className="flex flex-col gap-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h3 className="font-display text-heading-2">
              {requestsCopy.incoming(item.counterpart.displayName)}
            </h3>
            <p className="mt-1 font-body text-body text-text-secondary">
              {requestsCopy.incomingBody}
            </p>
          </div>
          <Badge tone="accent">{requestsCopy.incomingBadge}</Badge>
        </div>

        <ConsentChoiceField
          value={consent}
          onChange={setConsent}
          legend={requestsCopy.consentLegend}
          disabled={disabled}
        />

        <div className="flex flex-wrap items-center gap-2">
          <Button onClick={() => decide(true)} loading={deciding} disabled={disabled}>
            {requestsCopy.accept[consent]}
          </Button>
          <Button variant="ghost" onClick={() => decide(false)} disabled={disabled}>
            {requestsCopy.decline}
          </Button>
          <ConsentDetails trigger={requestsCopy.detailsTrigger} />
        </div>

        {failure === null ? null : (
          <Alert tone="danger" title={requestsCopy.actionErrors[failure]} />
        )}
      </Card>
    </li>
  );
}
