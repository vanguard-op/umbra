import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { SignInForm } from "../../../../components/sign-in/sign-in-form";
import {
  DEFAULT_ADMIN_PATH,
  sanitizeAdminReturnPath,
} from "../../../../lib/server/return-path";
import { readUsableAdminSession } from "../../../../lib/server/session";

export const metadata: Metadata = {
  title: "Staff sign-in — Umbra",
};

export const dynamic = "force-dynamic";

interface SignInPageProps {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}

function first(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

/** Staff sign-in (Screen 19): staff email, then the one-time second factor. */
export default async function AdminSignInPage({ searchParams }: SignInPageProps) {
  const params = await searchParams;
  const next = sanitizeAdminReturnPath(first(params.next)) ?? DEFAULT_ADMIN_PATH;
  const expired = first(params.expired) === "1";

  const session = await readUsableAdminSession();
  if (session !== null) redirect(next);

  return (
    <div className="flex flex-col gap-8">
      <div className="flex flex-col gap-2">
        <h1 className="font-display text-display-2 text-text-primary">Staff sign-in</h1>
        <p className="max-w-prose font-body text-body text-text-secondary">
          Use your staff address. A one-time code confirms it is you before the console opens.
        </p>
      </div>
      <SignInForm next={next} expired={expired} />
    </div>
  );
}
