"use client";

/**
 * Screen 14, Connections (FEAT-006).
 *
 * Each provider card owns its grant status and scope list (Screen 14 → Visual Focus). Connect asks
 * the server for a consent URL and opens it; Disconnect confirms, then revokes. The screen keeps
 * the last loaded grants visible while offline and disables every write with the reason shown.
 */
import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";

import {
  Alert,
  Badge,
  Button,
  Card,
  Dialog,
  EmptyState,
  Icon,
  buttonClassName,
} from "../../../../components/primitives";
import { useTelemetry } from "../../../../lib/telemetry";

import { connectionsCopy } from "../copy";
import { ScreenHeader } from "../screen-header";
import { useOnline } from "../use-online";
import type { ActionErrorCode, ActionResult } from "../types";
import {
  providerStateLabel,
  providerStateTone,
  scopeLabels,
  type Provider,
  type ProviderCardData,
} from "./format";
import type { ConnectionStartResult } from "./connection-actions";

export interface ConnectionsViewProps {
  readonly cards: readonly ProviderCardData[];
  readonly connectionsCount: number;
  readonly onStart: (input: { provider: Provider }) => Promise<ConnectionStartResult>;
  readonly onRevoke: (input: { connectionId: string }) => Promise<ActionResult>;
}

function connectFailure(code: ActionErrorCode): string {
  if (code === "unauthenticated") return connectionsCopy.errors.signedOut;
  if (code === "network") return connectionsCopy.errors.connectOffline;
  if (code === "rate_limited") return connectionsCopy.errors.connectRateLimited;
  return connectionsCopy.errors.connectBody;
}

function disconnectFailure(code: ActionErrorCode): string {
  if (code === "unauthenticated") return connectionsCopy.errors.signedOut;
  if (code === "not_found" || code === "conflict") {
    return connectionsCopy.errors.alreadyRevoked;
  }
  return connectionsCopy.errors.disconnect;
}

function ProviderCard({
  card,
  online,
  busy,
  pending,
  onConnect,
  onDisconnect,
}: {
  readonly card: ProviderCardData;
  readonly online: boolean;
  readonly busy: boolean;
  readonly pending: boolean;
  readonly onConnect: (card: ProviderCardData) => void;
  readonly onDisconnect: (card: ProviderCardData) => void;
}) {
  const headingId = `connection-${card.provider}`;
  const stateLabel = providerStateLabel(card.state);
  const scopes = card.scopes.length === 0 ? [] : scopeLabels(card.scopes);

  return (
    <Card as="section" className="flex flex-col gap-4">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex flex-col gap-2">
          <h2 id={headingId} className="text-heading-2 text-text-primary">
            {card.label}
          </h2>
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
            <Badge tone={providerStateTone(card.state, card.status)}>{stateLabel}</Badge>
            {card.connectedLabel === null ? null : (
              <span className="text-caption text-text-secondary">
                {card.connectedLabel}
              </span>
            )}
            {card.revokedLabel === null ? null : (
              <span className="text-caption text-text-secondary">
                {card.revokedLabel}
              </span>
            )}
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          {card.state === "connected" ? (
            <Button
              variant="outline"
              disabled={!online || busy}
              onClick={() => onDisconnect(card)}
            >
              {connectionsCopy.disconnect}
            </Button>
          ) : (
            <>
              <Button
                isPending={pending}
                disabled={!online || busy}
                onClick={() => onConnect(card)}
              >
                {card.state === "reconnect"
                  ? connectionsCopy.reconnect
                  : connectionsCopy.connect}
              </Button>
              {card.state === "reconnect" ? (
                <Button
                  variant="outline"
                  disabled={!online || busy}
                  onClick={() => onDisconnect(card)}
                >
                  {connectionsCopy.disconnect}
                </Button>
              ) : null}
            </>
          )}
        </div>
      </div>

      {card.state === "reconnect" ? (
        <p className="text-body text-text-secondary">{connectionsCopy.reconnectBody}</p>
      ) : null}

      <div className="flex flex-col gap-2 border-t border-border pt-4">
        <p className="text-caption text-text-secondary">
          {connectionsCopy.scopesLabel}
        </p>
        {scopes.length === 0 ? (
          <p className="text-body text-text-secondary">
            {connectionsCopy.scopesEmpty}
          </p>
        ) : (
          <ul className="flex flex-col gap-1">
            {scopes.map((label) => (
              <li key={label} className="flex items-start gap-2 text-body text-text-primary">
                <Icon name="check" size="sm" className="mt-1 text-sage-700" />
                <span className="min-w-0 break-words">{label}</span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </Card>
  );
}

export function ConnectionsView({
  cards,
  connectionsCount,
  onStart,
  onRevoke,
}: ConnectionsViewProps) {
  const router = useRouter();
  const telemetry = useTelemetry();
  const online = useOnline();
  const [, startTransition] = useTransition();
  const [busyProvider, setBusyProvider] = useState<Provider | null>(null);
  const [connectError, setConnectError] = useState<string | null>(null);
  const [launchUrl, setLaunchUrl] = useState<string | null>(null);
  const [disconnectTarget, setDisconnectTarget] = useState<ProviderCardData | null>(null);
  const [disconnecting, setDisconnecting] = useState(false);
  const [disconnectError, setDisconnectError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const busy = busyProvider !== null || disconnecting;
  const targetLabel = disconnectTarget?.label ?? "";

  async function startConsent(card: ProviderCardData): Promise<void> {
    if (busy) return;
    setBusyProvider(card.provider);
    setConnectError(null);
    setLaunchUrl(null);
    setNotice(null);

    const result = await onStart({ provider: card.provider });
    setBusyProvider(null);

    if (!result.ok) {
      setConnectError(connectFailure(result.code));
      return;
    }

    const opened = window.open(result.authorizationUrl, "_blank");
    if (opened === null) {
      // A browser can block a window opened after an await; keep a direct link as the recovery path.
      setLaunchUrl(result.authorizationUrl);
      return;
    }
    opened.opener = null;
  }

  function openDisconnect(card: ProviderCardData): void {
    if (busy) return;
    setDisconnectError(null);
    setDisconnectTarget(card);
  }

  function closeDisconnect(): void {
    if (disconnecting) return;
    setDisconnectTarget(null);
    setDisconnectError(null);
  }

  async function confirmDisconnect(): Promise<void> {
    if (disconnectTarget === null || disconnectTarget.connectionId === null || disconnecting) {
      return;
    }
    setDisconnecting(true);
    setDisconnectError(null);

    const result = await onRevoke({ connectionId: disconnectTarget.connectionId });
    setDisconnecting(false);

    if (!result.ok) {
      setDisconnectError(disconnectFailure(result.code));
      return;
    }

    // EVT-021: the provider grant is revoked.
    telemetry.dispatch("connection_revoked", { provider: disconnectTarget.provider });
    setNotice(connectionsCopy.disconnectedNotice(disconnectTarget.label));
    setDisconnectTarget(null);
    startTransition(() => {
      router.refresh();
    });
  }

  return (
    <div className="flex flex-col gap-8">
      <ScreenHeader
        backHref="/settings"
        backLabel={connectionsCopy.back}
        title={connectionsCopy.title}
        intro={connectionsCopy.intro}
      />

      {online ? null : (
        <Alert tone="warning" title={connectionsCopy.offline.title}>
          {connectionsCopy.offline.body}
        </Alert>
      )}

      {notice === null ? null : <Alert tone="success">{notice}</Alert>}

      {connectError === null ? null : (
        <Alert tone="error" title={connectionsCopy.errors.connect}>
          {connectError}
        </Alert>
      )}

      {launchUrl === null ? null : (
        <Alert
          tone="warning"
          title={connectionsCopy.errors.launch}
          action={
            <a
              href={launchUrl}
              target="_blank"
              rel="noreferrer noopener"
              className={buttonClassName("outline")}
            >
              {connectionsCopy.errors.launchAction}
            </a>
          }
        >
          {connectionsCopy.errors.launchBody}
        </Alert>
      )}

      {connectionsCount === 0 ? (
        <EmptyState
          title={connectionsCopy.empty.title}
          body={connectionsCopy.empty.body}
          headingLevel={2}
        />
      ) : null}

      <div className="flex flex-col gap-5">
        {cards.map((card) => (
          <ProviderCard
            key={card.provider}
            card={card}
            online={online}
            busy={busy}
            pending={busyProvider === card.provider}
            onConnect={(selected) => void startConsent(selected)}
            onDisconnect={openDisconnect}
          />
        ))}
      </div>

      <Dialog
        open={disconnectTarget !== null}
        onClose={closeDisconnect}
        title={connectionsCopy.disconnectDialog.title(targetLabel)}
        description={connectionsCopy.disconnectDialog.body(targetLabel)}
        dismissLabel={connectionsCopy.disconnectDialog.close}
        footer={
          <>
            <Button
              variant="ghost"
              disabled={disconnecting}
              onClick={closeDisconnect}
            >
              {connectionsCopy.disconnectDialog.cancel}
            </Button>
            <Button
              variant="destructive"
              isPending={disconnecting}
              disabled={!online || disconnecting}
              onClick={() => void confirmDisconnect()}
            >
              {disconnecting
                ? connectionsCopy.disconnectDialog.disconnecting
                : connectionsCopy.disconnectDialog.confirm}
            </Button>
          </>
        }
      >
        {disconnectError === null ? null : (
          <Alert tone="error">{disconnectError}</Alert>
        )}
        {online ? null : (
          <p className="text-caption text-text-secondary">
            {connectionsCopy.errors.offline}
          </p>
        )}
      </Dialog>
    </div>
  );
}
