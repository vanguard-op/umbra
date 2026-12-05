import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { describe, expect, it } from "vitest";

// branding.md → Brand Mark & Logo System: the ledger owns the mark, and the
// console ships a byte-identical copy so drift on either side fails the test
// instead of serving a stale icon.
// Vitest runs with the app package as its working directory.
const ledger = resolve(process.cwd(), "../../.assets/brand/favicon.svg");
const served = resolve(process.cwd(), "public/favicon.svg");

describe("brand favicon", () => {
  it("ships the ledger favicon unchanged", () => {
    expect(readFileSync(served)).toEqual(readFileSync(ledger));
  });

  it("is an SVG mark carrying the brand fill", () => {
    const svg = readFileSync(served, "utf8");

    expect(svg).toMatch(/^<svg[\s>]/);
    expect(svg).toContain('fill="#4B3FBF"');
  });
});
