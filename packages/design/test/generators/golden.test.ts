import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { describe, expect, it } from "vitest";

import { generateArtifacts, packageRoot } from "../../src/build.ts";
import { defaultBrandingPath, parseBranding } from "../../src/tokens/parse.ts";

const tokenSet = parseBranding(readFileSync(defaultBrandingPath(), "utf8"));
const artifacts = generateArtifacts(tokenSet);
const goldenRoot = resolve(packageRoot(), "test/golden");

describe("committed goldens", () => {
  it("keeps the CSS bridge byte-identical", () => {
    expect(artifacts["css/tokens.css"]).toBe(
      readFileSync(resolve(goldenRoot, "tokens.css"), "utf8"),
    );
  });

  it("keeps the machine-readable export byte-identical", () => {
    expect(artifacts["tokens.json"]).toBe(
      readFileSync(resolve(goldenRoot, "tokens.json"), "utf8"),
    );
  });

  it("keeps the Dart token layer byte-identical", () => {
    expect(artifacts["dart/umbra_tokens.dart"]).toBe(
      readFileSync(resolve(goldenRoot, "umbra_tokens.dart"), "utf8"),
    );
  });
});
