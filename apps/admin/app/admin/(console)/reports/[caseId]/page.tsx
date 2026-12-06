import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { CaseDetailView } from "../../../../../components/case/case-detail-view";
import {
  CaseFailure,
  CaseMissing,
} from "../../../../../components/case/case-failure";
import {
  decideHoldAction,
  resolveCaseAction,
  suspendAccountAction,
  suspendShadowAction,
  warnAccountAction,
} from "../../../../actions/cases";
import { getAdminCase } from "../../../../../lib/server/admin-api";
import {
  adminSignInPathFor,
  sanitizeAdminReturnPath,
} from "../../../../../lib/server/return-path";
import { readUsableAdminSession } from "../../../../../lib/server/session";
import { currentStaff } from "../../_data/staff";

export const metadata: Metadata = {
  title: "Case · Umbra",
  description: "One Trust and Safety case with its thread and review controls.",
};

type Params = Promise<{ caseId: string }>;
type SearchParams = Promise<Record<string, string | string[] | undefined>>;

function firstValue(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

/** Screen 21: one case, read server-side within the caller's role and region. */
export default async function CaseDetailPage({
  params,
  searchParams,
}: Readonly<{ params: Params; searchParams: SearchParams }>) {
  const staff = await currentStaff();
  if (staff === null) redirect(adminSignInPathFor("/admin", ""));

  const [{ caseId }, search] = await Promise.all([params, searchParams]);
  const backHref = sanitizeAdminReturnPath(firstValue(search.from)) ?? "/admin";
  const casePath =
    backHref === "/admin"
      ? `/admin/reports/${caseId}`
      : `/admin/reports/${caseId}?from=${encodeURIComponent(backHref)}`;
  const session = await readUsableAdminSession();
  if (session === null) redirect(adminSignInPathFor(casePath, "", true));

  const result = await getAdminCase(session.accessToken, caseId);
  if (!result.ok) {
    if (result.failure.code === "unauthenticated") {
      redirect(adminSignInPathFor(casePath, "", true));
    }
    if (
      result.failure.code === "not_found" ||
      result.failure.code === "forbidden"
    ) {
      return <CaseMissing backHref={backHref} />;
    }
    return (
      <CaseFailure
        code={result.failure.code}
        retryHref={casePath}
        backHref={backHref}
      />
    );
  }

  return (
    <CaseDetailView
      detail={result.data}
      now={new Date()}
      canResolve={staff.capabilities.includes("resolve_case")}
      canDecideHold={staff.capabilities.includes("decide_hold")}
      canEnforce={staff.capabilities.includes("resolve_case")}
      resolveAction={resolveCaseAction}
      decideHoldAction={decideHoldAction}
      suspendShadowAction={suspendShadowAction}
      suspendAccountAction={suspendAccountAction}
      warnAccountAction={warnAccountAction}
      backHref={backHref}
    />
  );
}
