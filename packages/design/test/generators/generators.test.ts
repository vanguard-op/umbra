import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";

import { describe, expect, it } from "vitest";

import { generateArtifacts, packageRoot } from "../../src/build.ts";
import { dartName } from "../../src/generators/naming.ts";
import { defaultBrandingPath, parseBranding } from "../../src/tokens/parse.ts";

const tokenSet = parseBranding(readFileSync(defaultBrandingPath(), "utf8"));
const artifacts = generateArtifacts(tokenSet);
const css = artifacts["css/tokens.css"];
const json = artifacts["tokens.json"];
const dart = artifacts["dart/umbra_tokens.dart"];

function hash(value: string): string {
  return createHash("sha256").update(value).digest("hex");
}

describe("token generators", () => {
  it("regenerates deterministically", () => {
    const first = generateArtifacts(tokenSet);
    const second = generateArtifacts(tokenSet);
    expect(hash(JSON.stringify(first))).toBe(hash(JSON.stringify(second)));
  });

  it("writes LF files with one trailing newline", () => {
    for (const value of [css, json, dart]) {
      expect(value.endsWith("\n")).toBe(true);
      expect(value.endsWith("\n\n")).toBe(false);
      expect(value.includes("\r")).toBe(false);
    }
  });

  it("emits both modes and the Tailwind theme bridge", () => {
    expect(css).toContain("@theme {");
    expect(css).toContain("--color-ink-100: var(--umbra-ink-100);");
    expect(css).toContain("--text-display-1: var(--umbra-type-display-1-size);");
    expect(css).toContain(":root {");
    expect(css).toContain('[data-theme="dark"]');
    expect(css).toContain("@media (prefers-color-scheme: dark)");
    expect(css).toContain("@media (min-width: 440px)");
    expect(css).toContain("--umbra-dusk-700: #0B3A6E;");
    expect(css).toContain("--umbra-dusk-700: #8CC8EE;");
    expect(css).toContain("0 0 0 1px var(--umbra-ink-300)");
  });

  it("emits Tailwind breakpoints as static lengths with mobile as the base", () => {
    expect(css).toContain("--breakpoint-phablet: 440px;");
    expect(css).toContain("--breakpoint-tablet: 768px;");
    expect(css).toContain("--breakpoint-desktop: 1024px;");
    expect(css).not.toMatch(/^--breakpoint-[\w-]+:\s*var\(/mu);
    // Mobile is the unprefixed base; a 0px entry would collapse `container`.
    expect(css).not.toMatch(/^--breakpoint-mobile:/mu);
  });

  it("emits all five buttons and four input states", () => {
    for (const variant of ["primary", "secondary", "outline", "ghost", "destructive"]) {
      expect(css).toContain(`--umbra-button-${variant}-background:`);
      expect(css).toContain(`--umbra-button-${variant}-height:`);
    }
    for (const state of ["default", "focus", "error", "disabled"]) {
      expect(css).toContain(`--umbra-input-${state}-border-color:`);
      expect(css).toContain(`--umbra-input-${state}-foreground:`);
    }
  });

  it("emits a complete Dart token layer", () => {
    expect(dart).toContain("class UmbraColorTokens extends ThemeExtension");
    expect(dart).toContain("static const UmbraColorTokens light");
    expect(dart).toContain("static const UmbraColorTokens dark");
    expect(dart).toContain("class UmbraTypography");
    expect(dart).toContain("class UmbraSpacing");
    expect(dart).toContain("class UmbraSizing");
    expect(dart).toContain("class UmbraRadii");
    expect(dart).toContain("class UmbraShadows");
    expect(dart).toContain("class UmbraFocusTokens extends ThemeExtension");
    expect(dart).toContain("class UmbraButtonTokens extends ThemeExtension");
    expect(dart).toContain("class UmbraInputTokens extends ThemeExtension");
    expect(dart).toContain("UmbraDeviceClass umbraDeviceClassForWidth(double width)");
    expect(dart).toContain("UmbraButtonTokens resolve");
    expect(dart).toContain("UmbraInputTokens resolve");
    expect(dart).toContain("spreadRadius: 1");
    expect(dart).not.toContain("Colors.");
  });

  it("exposes the same token set in CSS and Dart", () => {
    for (const color of tokenSet.colors) {
      expect(css).toContain(`--color-${color.name}:`);
      expect(dart).toContain(`final Color ${dartName(color.name)};`);
    }
    for (const role of tokenSet.roles) {
      expect(css).toContain(`--color-${role.name}:`);
      expect(dart).toContain(`final Color ${dartName(role.name)};`);
    }
    for (const token of tokenSet.spacing) {
      expect(css).toContain(`--umbra-${token.name}:`);
      expect(dart).toContain(`final double ${dartName(token.name)};`);
    }
    for (const token of tokenSet.sizing) {
      expect(css).toContain(`--umbra-size-${token.name}:`);
      expect(dart).toContain(`final double ${dartName(token.name)};`);
    }
    for (const token of tokenSet.radii) {
      expect(css).toContain(`--umbra-${token.name}:`);
      expect(dart).toContain(`static const double ${dartName(token.name.replace(/^radius-/u, ""))} =`);
    }
  });

  it("keeps the committed Dart mirror in sync when it exists", () => {
    const mirror = resolve(
      packageRoot(),
      "../..",
      "apps/mobile/lib/theme/generated/umbra_tokens.dart",
    );
    if (!existsSync(mirror)) {
      return;
    }
    expect(readFileSync(mirror, "utf8")).toBe(dart);
  });
});
