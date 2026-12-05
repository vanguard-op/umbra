import type { Metadata } from "next";

import { OpenCaseForm } from "../../../components/console/open-case-form";
import { Card } from "../../../components/ui";

export const metadata: Metadata = {
  title: "Cases — Umbra",
};

export const dynamic = "force-dynamic";

/**
 * Admin landing (Screen 20; FEAT-014).
 *
 * This phase ships case detail only, so the queue, metrics, and filters are not
 * drawn yet. The landing is the sign-in destination and the target of the Case
 * Detail breadcrumb, so it offers the one path that exists today: open a case by
 * its identifier. The console shell carries the staff banner and sign-out.
 */
export default function AdminLandingPage() {
  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-2">
        <h1 className="font-display text-heading-1 text-text-primary">Cases</h1>
        <p className="max-w-prose font-body text-body text-text-secondary">
          The case queue arrives with the Admin Console. For now, open a case by its identifier.
        </p>
      </div>

      <Card className="max-w-md">
        <OpenCaseForm />
      </Card>
    </div>
  );
}
