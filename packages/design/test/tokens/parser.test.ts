import { readFileSync } from "node:fs";

import { describe, expect, it } from "vitest";

import { defaultBrandingPath, parseBranding } from "../../src/tokens/parse.ts";
import { TokenParseError } from "../../src/tokens/types.ts";

const branding = readFileSync(defaultBrandingPath(), "utf8");
const tokenSet = parseBranding(branding);

function withoutLine(markdown: string, needle: string): string {
  return markdown
    .split("\n")
    .filter((line) => !line.includes(needle))
    .join("\n");
}

describe("branding parser", () => {
  it("emits every declared colour family and shade in both modes", () => {
    expect(tokenSet.colors).toHaveLength(25);

    const families: Readonly<Record<string, readonly number[]>> = {
      ink: [100, 200, 300, 700, 900],
      dusk: [100, 300, 500, 700, 900],
      sage: [100, 300, 500, 700, 900],
      clay: [100, 300, 500, 700, 900],
      crimson: [100, 300, 500, 700, 900],
    };
    for (const [family, shades] of Object.entries(families)) {
      const declared = tokenSet.colors
        .filter((color) => color.family === family)
        .map((color) => color.shade);
      expect(declared, family).toEqual(shades);
    }

    expect(tokenSet.colors.find((color) => color.name === "ink-100")).toMatchObject({
      light: "#F5F3F1",
      dark: "#1C1B1F",
    });
    expect(tokenSet.colors.find((color) => color.name === "crimson-900")).toMatchObject({
      light: "#4A1019",
      dark: "#F2B8BF",
    });
    expect(tokenSet.colors.find((color) => color.name === "dusk-700")).toMatchObject({
      light: "#0B3A6E",
      dark: "#8CC8EE",
    });
  });

  it("carries every structural role", () => {
    expect(tokenSet.roles.map((role) => role.name)).toEqual([
      "surface",
      "surface-secondary",
      "text-primary",
      "text-secondary",
      "border",
      "status-bar",
      "system-nav-bar",
      "theme-color",
    ]);
    expect(tokenSet.roles.find((role) => role.name === "theme-color")?.token).toBe(
      "dusk-700",
    );
  });

  it("carries the type scale for all four device classes", () => {
    expect(tokenSet.typography).toHaveLength(8);
    for (const token of tokenSet.typography) {
      for (const device of ["mobile", "phablet", "tablet", "desktop"] as const) {
        expect(token.values[device].size).toBeGreaterThan(0);
        expect(token.values[device].weight).toBeGreaterThanOrEqual(400);
        expect(token.values[device].lineHeight).toBeGreaterThan(0);
      }
    }
    expect(tokenSet.typography.find((token) => token.name === "display-1")?.values).toEqual({
      mobile: { size: 36, weight: 500, lineHeight: 1.1 },
      phablet: { size: 36, weight: 500, lineHeight: 1.1 },
      tablet: { size: 48, weight: 500, lineHeight: 1.1 },
      desktop: { size: 64, weight: 500, lineHeight: 1.1 },
    });
    expect(tokenSet.typography.find((token) => token.name === "label")?.font).toBe("body");
  });

  it("carries spacing, sizing, radii, and shadows per device or mode", () => {
    expect(tokenSet.spacing).toHaveLength(8);
    expect(tokenSet.sizing).toHaveLength(5);
    expect(tokenSet.radii).toHaveLength(4);
    expect(tokenSet.shadows).toHaveLength(4);
    expect(tokenSet.spacing.find((token) => token.name === "space-4")?.values).toEqual({
      mobile: 16,
      phablet: 16,
      tablet: 16,
      desktop: 16,
    });
    expect(tokenSet.sizing.find((token) => token.name === "button-height")?.values).toEqual({
      mobile: 48,
      phablet: 48,
      tablet: 48,
      desktop: 44,
    });
    expect(tokenSet.radii.find((token) => token.name === "radius-full")?.value).toBe(999);
    expect(tokenSet.shadows[0]).toMatchObject({
      name: "shadow-1",
      light: "0 1px 2px rgba(33,31,29,0.08)",
      dark: "0 1px 2px rgba(0,0,0,0.40)",
    });
    expect(tokenSet.darkSurfaceBorder).toEqual({ width: 1, color: "ink-300" });
  });

  it("covers five button variants and four input states", () => {
    expect(tokenSet.components.buttons.map((button) => button.name)).toEqual([
      "Primary",
      "Secondary",
      "Outline",
      "Ghost",
      "Destructive",
    ]);
    expect(tokenSet.components.inputs.map((input) => input.name)).toEqual([
      "Default",
      "Focus",
      "Error",
      "Disabled",
    ]);
    expect(tokenSet.components.disabledOpacity).toBe(0.6);
    expect(tokenSet.components.buttons[0]?.hover.background).toBe("dusk-700");
    expect(tokenSet.components.buttons[0]?.hover.backgroundDarken).toBe(0.06);
    expect(tokenSet.components.buttons[1]?.hover.background).toBe("dusk-100");
    expect(tokenSet.components.buttons[2]?.hover.background).toBe("surface");
    expect(tokenSet.components.buttons[2]?.hover.foreground).toBe("dusk-700");
  });

  it("reads the focus ring and contrast targets from accessibility", () => {
    expect(tokenSet.focus).toEqual({ width: 2, offset: 2, color: "dusk-500" });
    expect(tokenSet.contrastTargets).toEqual({ normal: 4.5, large: 3, nonText: 3 });
  });

  it("fails when a required section is missing", () => {
    const broken = branding.replace("### Typography", "### Type");
    expect(() => parseBranding(broken)).toThrow(TokenParseError);
  });

  it("fails when a declared row is removed", () => {
    const broken = withoutLine(branding, "| `label` | 13px | 14px | 500 | 1.3 |");
    expect(() => parseBranding(broken)).toThrow(/missing: label/u);
  });

  it("fails when a size is not a px value", () => {
    const broken = branding.replace(
      "| `display-1` | 36px | 48px | 64px | 500 | 1.1 | Welcome and onboarding headlines |",
      "| `display-1` | 36 | 48px | 64px | 500 | 1.1 | Welcome and onboarding headlines |",
    );
    expect(() => parseBranding(broken)).toThrow(/must be a px value/u);
  });

  it("fails when a colour shade is dropped", () => {
    const broken = withoutLine(branding, "| `sage-300` | #B7DCC4 | #2E5439 |");
    expect(() => parseBranding(broken)).toThrow(/sage-300/u);
  });
});
