import { describe, expect, it } from "vitest";

import { redactForLog } from "../../lib/server/redact";

describe("log redaction (C-002 sensitive fields)", () => {
  it("strips message bodies, case detail, notes, reasons, and identity", () => {
    const redacted = redactForLog({
      caseId: "report-1",
      status: "open",
      category: "safety",
      body: "private message",
      detail: "reporter description",
      note: "staff note",
      reason: "audit reason",
      reporterRef: "ref-1",
      email: "dana@example.com",
      displayName: "Dana",
      nested: { reason: "nested reason", count: 3 },
    });

    expect(redacted.body).toBe("[redacted]");
    expect(redacted.detail).toBe("[redacted]");
    expect(redacted.note).toBe("[redacted]");
    expect(redacted.reason).toBe("[redacted]");
    expect(redacted.reporterRef).toBe("[redacted]");
    expect(redacted.email).toBe("[redacted]");
    expect(redacted.displayName).toBe("[redacted]");
    expect(redacted.caseId).toBe("report-1");
    expect(redacted.status).toBe("open");
    expect(redacted.category).toBe("safety");
    const nested = redacted.nested as Record<string, unknown>;
    expect(nested.reason).toBe("[redacted]");
    expect(nested.count).toBe(3);
  });

  it("leaves arrays of enumerations intact", () => {
    expect(redactForLog({ statuses: ["open", "resolved"], count: 2 })).toEqual({
      statuses: ["open", "resolved"],
      count: 2,
    });
  });
});
