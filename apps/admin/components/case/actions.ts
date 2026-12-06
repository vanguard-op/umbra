import type {
  EnforcementOutcome,
  HoldDecisionStatus,
  ResolutionStatus,
} from "../../lib/enforcement";

/** A server action reference passed from the page to a client leaf. */
export type ResolveCaseAction = (input: {
  caseId: string;
  status: ResolutionStatus;
  reason: string;
}) => Promise<EnforcementOutcome>;

export type DecideHoldAction = (input: {
  caseId: string;
  holdId: string;
  status: HoldDecisionStatus;
  reason: string;
}) => Promise<EnforcementOutcome>;

export type SuspendShadowAction = (input: {
  caseId: string;
  shadowId: string;
  reason: string;
}) => Promise<EnforcementOutcome>;

export type SuspendAccountAction = (input: {
  caseId: string;
  userId: string;
  reason: string;
}) => Promise<EnforcementOutcome>;

export type WarnAccountAction = (input: {
  caseId: string;
  userId: string;
  reason: string;
}) => Promise<EnforcementOutcome>;
