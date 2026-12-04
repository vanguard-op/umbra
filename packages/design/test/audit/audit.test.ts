import { spawnSync } from "node:child_process";
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

import { afterAll, describe, expect, it } from "vitest";

import { packageRoot } from "../../src/build.ts";
import { renderTokensJson } from "../../src/generators/tokens-json.ts";
import { auditProject } from "../../src/audit/scan.ts";
import { defaultBrandingPath, parseBranding } from "../../src/tokens/parse.ts";

const tokenSet = parseBranding(readFileSync(defaultBrandingPath(), "utf8"));
const fixtureRoot = resolve(packageRoot(), "test/fixtures/audit");
const temporaryRoots: string[] = [];

function project(fixture: "clean" | "offending"): {
  readonly root: string;
  readonly tokensPath: string;
} {
  const root = mkdtempSync(join(tmpdir(), `umbra-audit-${fixture}-`));
  temporaryRoots.push(root);
  cpSync(join(fixtureRoot, fixture), root, { recursive: true });
  const tokensPath = join(root, "tokens.json");
  writeFileSync(tokensPath, renderTokensJson(tokenSet), "utf8");
  return { root, tokensPath };
}

afterAll(() => {
  for (const root of temporaryRoots) {
    rmSync(root, { recursive: true, force: true });
  }
});

describe("token audit", () => {
  it("stays clean when consumers use token references", () => {
    const { root, tokensPath } = project("clean");
    expect(auditProject({ root, tokensPath })).toEqual([]);
  });

  it("reports raw colour, px size, and shadow literals with their token", () => {
    const { root, tokensPath } = project("offending");
    const findings = auditProject({ root, tokensPath });
    expect(findings.length).toBeGreaterThanOrEqual(5);

    const dusk = findings.find((finding) => finding.literal === "#4B3FBF");
    expect(dusk?.tokens).toContain("dusk-700 (light)");

    const spacing = findings.find((finding) => finding.literal === "16px");
    expect(spacing?.tokens).toContain("space-4");

    const shadow = findings.find((finding) => finding.kind === "css-shadow");
    expect(shadow?.tokens).toContain("shadow-1 (light)");

    const dartColour = findings.find((finding) => finding.literal === "Color(0xFFF5F3F1)");
    expect(dartColour?.tokens).toContain("ink-100 (light)");

    const fontSize = findings.find((finding) => finding.literal === "fontSize: 15");
    expect(fontSize?.tokens).toContain("body@mobile");

    const radius = findings.find((finding) => finding.kind === "dart-radius");
    expect(radius?.tokens).toContain("radius-md");

    expect(findings.some((finding) => finding.kind === "dart-shadow")).toBe(true);
  });

  it("exits non-zero from the CLI on an offending tree", () => {
    const { root, tokensPath } = project("offending");
    const result = spawnSync(
      process.execPath,
      ["src/audit/cli.ts", "--root", root, "--tokens", tokensPath],
      { cwd: packageRoot(), encoding: "utf8" },
    );
    expect(result.status).toBe(1);
    expect(result.stdout).toContain("dusk-700 (light)");
    expect(result.stderr).toContain("inlined design value");
  });
});
