import type { Metadata } from "next";

import {
  beginSignIn,
  resendSecondFactor,
  verifySecondFactor,
} from "../../../actions/sign-in";
import { SignInForm } from "../../../../components/sign-in/sign-in-form";
import {
  DEFAULT_ADMIN_PATH,
  sanitizeAdminReturnPath,
} from "../../../../lib/server/return-path";

export const metadata: Metadata = {
  title: "Staff sign-in · Umbra",
  description: "Sign in to the Umbra Trust and Safety console.",
};

type SearchParams = Promise<Record<string, string | string[] | undefined>>;

function firstValue(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

/** Screen 19: one page state machine for the email step and the second factor. */
export default async function SignInPage({
  searchParams,
}: Readonly<{ searchParams: SearchParams }>) {
  const params = await searchParams;
  const nextPath =
    sanitizeAdminReturnPath(firstValue(params.next)) ?? DEFAULT_ADMIN_PATH;
  const expired = firstValue(params.expired) === "1";

  return (
    <SignInForm
      nextPath={nextPath}
      expired={expired}
      actions={{
        begin: beginSignIn,
        verify: verifySecondFactor,
        resend: resendSecondFactor,
      }}
    />
  );
}
