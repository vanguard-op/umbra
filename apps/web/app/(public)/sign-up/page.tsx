import type { Metadata } from "next";

import { sanitizeReturnPath } from "@/lib/auth/return-path";

import { readAttestation } from "../attestation-cookie";
import { SignUpForm, type SignUpMode } from "./sign-up-form";

export const metadata: Metadata = {
  title: "Create account",
};

interface SignUpPageProps {
  readonly searchParams: Promise<{
    readonly mode?: string | string[];
    readonly next?: string | string[];
  }>;
}

function first(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

/**
 * Screen 3: Create Account (FEAT-001, Flow 1).
 *
 * The screen is reachable only through Screen 2 for a create flow, so the page checks the
 * single-use attestation token before rendering the form. Sign-in reuses the same field and passkey
 * surface because the specification gives Welcome a Sign in entry but no separate screen.
 */
export default async function SignUpPage({ searchParams }: SignUpPageProps) {
  const params = await searchParams;
  const mode: SignUpMode = first(params.mode) === "sign-in" ? "sign-in" : "create";
  const next = sanitizeReturnPath(first(params.next));
  const attestationAvailable = mode === "sign-in" || (await readAttestation()) !== null;

  return (
    <SignUpForm
      mode={mode}
      attestationAvailable={attestationAvailable}
      {...(next === null ? {} : { next })}
    />
  );
}
