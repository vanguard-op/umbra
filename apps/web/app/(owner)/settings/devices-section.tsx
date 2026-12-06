"use client";

import { useId, useState } from "react";
import { useRouter } from "next/navigation";

import { Alert } from "@/components/primitives/alert";
import { Button } from "@/components/primitives/button";
import { Dialog } from "@/components/primitives/dialog";

import { settingsCopy } from "./copy";
import { formatDateTime } from "./format";
import { useOnline } from "./use-online";
import type { ActionErrorCode, ActionResult } from "./types";
import type { components } from "../../../lib/api/schema";

type Passkey = components["schemas"]["PasskeyCredentialView"];

export interface DevicesSectionProps {
  readonly devices: readonly Passkey[];
  readonly locale: string;
  readonly timeZone: string;
  readonly loadFailed?: boolean;
  readonly onRemove: (passkeyId: string) => Promise<ActionResult>;
}

const TRANSPORT_LABELS: Readonly<Record<string, string>> =
  settingsCopy.devices.transport;

/** The stored transports are one space-separated string; unknown tokens read as a plain passkey. */
function transportSummary(transports: string): string {
  const tokens = transports
    .trim()
    .split(/\s+/u)
    .filter((token) => token.length > 0);
  const labels = [
    ...new Set(
      tokens.map(
        (token) => TRANSPORT_LABELS[token] ?? settingsCopy.devices.transport.unknown,
      ),
    ),
  ];
  return labels.length === 0
    ? settingsCopy.devices.transport.unknown
    : labels.join(", ");
}

function removalFailure(code: ActionErrorCode): string {
  if (code === "unauthenticated") return settingsCopy.sessionEnded;
  if (code === "forbidden" || code === "conflict") {
    return settingsCopy.devices.removeProtected;
  }
  return settingsCopy.devices.removeError;
}

/**
 * Screen 18 Device section: the passkeys registered to the account, with one removal path.
 *
 * The section is deliberately quieter than the profile and notification blocks. Reads arrive from
 * a server component through the generated client; this leaf owns only the confirmation dialog, the
 * in-flight state, and the browser's offline flag. A removal the gateway refuses (for example, the
 * last passkey) is surfaced as its typed failure instead of being forced through.
 */
export function DevicesSection({
  devices,
  locale,
  timeZone,
  loadFailed = false,
  onRemove,
}: DevicesSectionProps) {
  const router = useRouter();
  const online = useOnline();
  const headingId = useId();
  const [target, setTarget] = useState<Passkey | null>(null);
  const [pending, setPending] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function confirmRemove(): Promise<void> {
    if (target === null || pending) return;
    setPending(true);
    setFailure(null);
    const result = await onRemove(target.id);
    setPending(false);
    if (result.ok) {
      setTarget(null);
      setNotice(settingsCopy.devices.removed);
      router.refresh();
      return;
    }
    setFailure(removalFailure(result.code));
  }

  return (
    <section
      aria-labelledby={headingId}
      className="flex flex-col gap-4 border-t border-border pt-6"
    >
      <div className="flex flex-col gap-1">
        <h2 id={headingId} className="font-display text-heading-2 text-text-primary">
          {settingsCopy.devices.heading}
        </h2>
        <p className="text-body text-text-secondary">{settingsCopy.devices.intro}</p>
      </div>

      {online ? null : (
        <p className="text-caption text-text-secondary">{settingsCopy.devices.offline}</p>
      )}

      {notice === null ? null : (
        <Alert
          tone="success"
          action={
            <Button variant="ghost" type="button" onClick={() => setNotice(null)}>
              {settingsCopy.devices.dismiss}
            </Button>
          }
        >
          {notice}
        </Alert>
      )}

      {loadFailed ? (
        <Alert
          tone="error"
          title={settingsCopy.devices.errorTitle}
          action={
            <Button variant="outline" type="button" onClick={() => router.refresh()}>
              {settingsCopy.devices.retry}
            </Button>
          }
        >
          {settingsCopy.devices.errorBody}
        </Alert>
      ) : devices.length === 0 ? (
        <p className="text-body text-text-secondary">{settingsCopy.devices.empty}</p>
      ) : (
        <ul aria-labelledby={headingId} className="flex flex-col">
          {devices.map((device) => {
            const transport = transportSummary(device.transports);
            const neverUsed =
              Date.parse(device.lastUsedAt) === Date.parse(device.createdAt);
            const timeLine = neverUsed
              ? settingsCopy.devices.neverUsed(
                  formatDateTime(device.createdAt, locale, timeZone),
                )
              : settingsCopy.devices.lastUsed(
                  formatDateTime(device.lastUsedAt, locale, timeZone),
                );
            return (
              <li
                key={device.id}
                className="flex flex-wrap items-start justify-between gap-3 border-t border-border py-4"
              >
                <div className="flex min-w-0 flex-1 flex-col gap-1">
                  <p className="text-body text-text-primary">{transport}</p>
                  <p className="text-caption text-text-secondary">{timeLine}</p>
                </div>
                <Button
                  variant="ghost"
                  type="button"
                  disabled={!online}
                  aria-label={settingsCopy.devices.removeLabel(
                    `${transport} (${timeLine})`,
                  )}
                  onClick={() => {
                    setFailure(null);
                    setTarget(device);
                  }}
                >
                  {settingsCopy.devices.remove}
                </Button>
              </li>
            );
          })}
        </ul>
      )}

      <Dialog
        open={target !== null}
        onClose={() => {
          if (!pending) setTarget(null);
        }}
        title={settingsCopy.devices.removeDialog.title}
        description={
          target === null
            ? settingsCopy.devices.removeDialog.title
            : settingsCopy.devices.removeDialog.body(transportSummary(target.transports))
        }
        dismissLabel={settingsCopy.devices.removeDialog.cancel}
        footer={
          <div className="flex flex-col gap-2 phablet:flex-row phablet:justify-end">
            <Button
              variant="ghost"
              type="button"
              disabled={pending}
              onClick={() => setTarget(null)}
            >
              {settingsCopy.devices.removeDialog.cancel}
            </Button>
            <Button
              type="button"
              variant="destructive"
              isPending={pending}
              disabled={!online || pending}
              onClick={confirmRemove}
            >
              {pending
                ? settingsCopy.devices.removing
                : settingsCopy.devices.removeDialog.confirm}
            </Button>
          </div>
        }
      >
        {failure === null ? null : <Alert tone="error">{failure}</Alert>}
      </Dialog>
    </section>
  );
}
