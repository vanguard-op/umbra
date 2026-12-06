import { readFileSync } from "node:fs";

import { describe, expect, it } from "vitest";

import { contrastRatio, isLargeText } from "../../src/tokens/contrast.ts";
import { defaultBrandingPath, parseBranding } from "../../src/tokens/parse.ts";

describe("contrast", () => {
  it("matches hand-computed pairs around the AA threshold", () => {
    expect(contrastRatio("#000000", "#FFFFFF")).toBeCloseTo(21, 2);
    expect(contrastRatio("#777777", "#FFFFFF")).toBeLessThan(4.5);
    expect(contrastRatio("#767676", "#FFFFFF")).toBeGreaterThan(4.5);
  });

  it("classifies large text by size and weight", () => {
    expect(isLargeText(24, 400)).toBe(true);
    expect(isLargeText(23.9, 400)).toBe(false);
    expect(isLargeText(18.66, 700)).toBe(true);
    expect(isLargeText(18.66, 600)).toBe(false);
    expect(isLargeText(18, 700)).toBe(false);
  });

  it("passes every declared pair in both modes and lists exempt pairs", () => {
    const tokenSet = parseBranding(readFileSync(defaultBrandingPath(), "utf8"));
    expect(tokenSet.contrast.some((pair) => pair.status === "fail")).toBe(false);
    expect(tokenSet.contrast.filter((pair) => pair.status === "exempt")).toHaveLength(12);
    expect(
      tokenSet.contrast.find(
        (pair) => pair.name === "Focus ring on surface" && pair.mode === "light",
      ),
    ).toMatchObject({ ratio: 4.81, target: 3, status: "pass" });
    expect(
      tokenSet.contrast.find(
        (pair) => pair.name === "Destructive button" && pair.mode === "dark",
      ),
    ).toMatchObject({ ratio: 4.62, status: "pass" });
  });
});
