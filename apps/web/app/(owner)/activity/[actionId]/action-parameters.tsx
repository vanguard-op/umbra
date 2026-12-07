import type { ReactNode } from "react";

import { actionDetailCopy } from "../copy";
import {
  formatActionDateTime,
  formatMoney,
  type ActionParameters,
} from "../format";

export interface ActionParametersProps {
  readonly parameters: ActionParameters;
  readonly locale: string;
  readonly timeZone: string;
  /** The version header already carries the amount, so a version's parameters omit the repeat. */
  readonly omitAmount?: boolean;
}

interface ParameterProps {
  readonly label: string;
  readonly wide?: boolean;
  readonly children: ReactNode;
}

function Parameter({ label, wide = false, children }: ParameterProps) {
  return (
    <div
      className={
        wide
          ? "flex flex-col gap-1 tablet:col-span-2"
          : "flex flex-col gap-1"
      }
    >
      <dt className="text-caption text-text-secondary">{label}</dt>
      <dd className="break-words text-body text-text-primary">{children}</dd>
    </div>
  );
}

/**
 * The category payload Screen 16 must show (FEAT-006, FEAT-008).
 *
 * The contract types `parameters` as a union without a discriminant, so each shape is recognised
 * by the field only that category carries. The owner's own plan text is rendered verbatim; the
 * purchase amount goes through the currency-aware formatter rather than a locale guess.
 */
export function ActionParametersView({
  parameters,
  locale,
  timeZone,
  omitAmount = false,
}: ActionParametersProps) {
  if (parameters == null) return null;

  if ("merchant" in parameters) {
    return (
      <dl className="grid grid-cols-1 gap-4 phablet:grid-cols-2">
        <Parameter label={actionDetailCopy.parameters.merchant}>
          {parameters.merchant}
        </Parameter>
        {omitAmount ? null : (
          <Parameter label={actionDetailCopy.parameters.amount}>
            <span className="font-mono">
              {formatMoney(parameters.amountCents, parameters.currency, locale)}
            </span>
          </Parameter>
        )}
      </dl>
    );
  }

  if ("title" in parameters) {
    return (
      <dl className="grid grid-cols-1 gap-4 phablet:grid-cols-2">
        <Parameter label={actionDetailCopy.parameters.event} wide>
          {parameters.title}
        </Parameter>
        <Parameter label={actionDetailCopy.parameters.startsAt}>
          {formatActionDateTime(parameters.startsAt, locale, timeZone)}
        </Parameter>
        <Parameter label={actionDetailCopy.parameters.endsAt}>
          {formatActionDateTime(parameters.endsAt, locale, timeZone)}
        </Parameter>
        <Parameter label={actionDetailCopy.parameters.participants} wide>
          {parameters.participants.join(", ")}
        </Parameter>
        {parameters.location === undefined || parameters.location.length === 0 ? null : (
          <Parameter label={actionDetailCopy.parameters.location} wide>
            {parameters.location}
          </Parameter>
        )}
      </dl>
    );
  }

  if ("dataDescription" in parameters) {
    return (
      <dl className="grid grid-cols-1 gap-4 phablet:grid-cols-2">
        <Parameter label={actionDetailCopy.parameters.recipient} wide>
          {parameters.recipient}
        </Parameter>
        <Parameter label={actionDetailCopy.parameters.dataDescription} wide>
          {parameters.dataDescription}
        </Parameter>
        <Parameter label={actionDetailCopy.parameters.purpose} wide>
          {parameters.purpose}
        </Parameter>
      </dl>
    );
  }

  return (
    <dl className="grid grid-cols-1 gap-4 phablet:grid-cols-2">
      <Parameter label={actionDetailCopy.parameters.recipient} wide>
        {parameters.recipient}
      </Parameter>
      <Parameter label={actionDetailCopy.parameters.subject} wide>
        {parameters.subject}
      </Parameter>
      <Parameter label={actionDetailCopy.parameters.message} wide>
        <span className="whitespace-pre-wrap">{parameters.body}</span>
      </Parameter>
    </dl>
  );
}
