"use server";

import type { ApiFailure } from "../../../lib/api/failures";
import { getPublicApi, getSessionApi } from "../../../lib/api/server";

import { storeAttestation } from "../attestation-cookie";

export type AgeFailureCode =
  | "under_age"
  | "network"
  | "rate_limited"
  | "validation"
  | "server"
  | "unauthenticated"
  | "unknown";

export type AgeOutcome =
  | { ok: true; destination: string }
  | { ok: false; code: AgeFailureCode; correlationId?: string };

function mapFailure(failure: ApiFailure): AgeOutcome {
  switch (failure.code) {
    case "forbidden":
      return { ok: false, code: "under_age" };
    case "network":
      return { ok: false, code: "network" };
    case "rate_limited":
      return { ok: false, code: "rate_limited" };
    case "validation":
    case "bad_request":
      return { ok: false, code: "validation" };
    case "unauthenticated":
      return { ok: false, code: "unauthenticated" };
    case "server_error":
    case "unavailable":
      return { ok: false, code: "server" };
    default:
      return {
        ok: false,
        code: "unknown",
        ...(failure.correlationId === undefined
          ? {}
          : { correlationId: failure.correlationId }),
      };
  }
}

/**
 * Records the adult statement (FEAT-001, EVT-002, Screen 2).
 *
 * A public visitor receives the single-use token Screen 3 consumes. A signed-in pending account is
 * attested through its bearer session and returns to Home, which is the state Screen 2 declares.
 * A false statement never creates an account; the gateway's 403 is mapped to the age-floor state.
 */
export async function submitAgeAttestation(isAdult: boolean): Promise<AgeOutcome> {
  const session = await getSessionApi();

  if (session !== null) {
    const result = await session.client.call("createAgeAttestation", {
      body: { isAdult },
    });
    if (!result.ok) return mapFailure(result.failure);
    return { ok: true, destination: "/home" };
  }

  const api = getPublicApi();
  const result = await api.call("createAgeAttestation", { body: { isAdult } });
  if (!result.ok) return mapFailure(result.failure);

  if (!isAdult) {
    // Defensive: the contract returns 403 for a false statement, so a 201 here must still never
    // create an account or advance the flow.
    return { ok: false, code: "under_age" };
  }

  await storeAttestation(result.data.attestationToken, result.data.expiresAt);
  return { ok: true, destination: "/sign-up" };
}
