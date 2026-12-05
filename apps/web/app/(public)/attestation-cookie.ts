import { cookies } from "next/headers";

/**
 * Short-lived age-attestation token handed from Screen 2 to Screen 3.
 *
 * C-001 makes the token transport-only and single-use. It is kept in an `HttpOnly` cookie scoped to
 * `/sign-up`, never in client JavaScript, and it is cleared as soon as registration consumes it or
 * the visitor leaves the flow.
 */
const ATTESTATION_COOKIE = "umbra_attestation";

export async function storeAttestation(token: string, expiresAt: string): Promise<void> {
  const remaining = Math.floor((Date.parse(expiresAt) - Date.now()) / 1_000);
  if (!Number.isFinite(remaining) || remaining <= 0) return;
  const store = await cookies();
  store.set(ATTESTATION_COOKIE, token, {
    httpOnly: true,
    secure: true,
    sameSite: "lax",
    path: "/sign-up",
    maxAge: remaining,
  });
}

export async function readAttestation(): Promise<string | null> {
  const store = await cookies();
  const token = store.get(ATTESTATION_COOKIE)?.value;
  return token === undefined || token.length === 0 ? null : token;
}

export async function clearAttestation(): Promise<void> {
  const store = await cookies();
  store.delete(ATTESTATION_COOKIE);
}
