import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { CaseDetailView } from "../../../../../components/case/case-detail-view";
import { CaseFailure } from "../../../../../components/case/case-failure";
import { CaseMissing } from "../../../../../components/case/case-missing";
import { getAdminCase } from "../../../../../lib/server/admin-api";
import { adminSignInPathFor } from "../../../../../lib/server/return-path";
import { readUsableAdminSession } from "../../../../../lib/server/session";

export const metadata: Metadata = {
  title: "Case detail — Umbra",
};

export const dynamic = "force-dynamic";

interface CasePageProps {
  params: Promise<{ caseId: string }>;
}

/** Case Detail (Screen 21; FEAT-011, FEAT-014). The server reads the case; no client fetches it. */
export default async function CaseDetailPage({ params }: CasePageProps) {
  const { caseId } = await params;
  const session = await readUsableAdminSession();
  if (session === null) {
    redirect(adminSignInPathFor(`/admin/reports/${caseId}`, "", true));
  }

  const result = await getAdminCase(session.accessToken, caseId);

  if (!result.ok) {
    switch (result.failure.code) {
      case "not_found":
        return <CaseMissing caseId={caseId} />;
      case "unauthenticated":
        redirect(adminSignInPathFor(`/admin/reports/${caseId}`, "", true));
      case "forbidden":
        return (
          <CaseFailure
            caseId={caseId}
            title="This case is outside your role"
            body="Your staff role cannot open this case. If you need access, ask a Trust and Safety Lead."
            retry={false}
          />
        );
      case "network":
        return (
          <CaseFailure
            caseId={caseId}
            title="The case could not be loaded"
            body="The console could not reach the case service. Check the connection and try again."
          />
        );
      case "unavailable":
        return (
          <CaseFailure
            caseId={caseId}
            title="The case service is unavailable"
            body="The case service is not answering right now. Try again in a moment."
          />
        );
      default:
        return (
          <CaseFailure
            caseId={caseId}
            title="The case could not be loaded"
            body="Something went wrong while loading this case. Try again."
          />
        );
    }
  }

  // Case age is computed against the request time, never a client clock.
  const now = new Date();
  return (
    <CaseDetailView detail={result.data} caseId={caseId} role={session.user.role} now={now} />
  );
}
