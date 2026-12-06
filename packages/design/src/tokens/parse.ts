import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { evaluateContrast, type ContrastSource } from "./contrast.ts";
import {
  extractSection,
  expectedNames,
  parseNumber,
  parsePx,
  parseTables,
  type MarkdownTable,
} from "./markdown.ts";
import {
  DEVICES,
  TokenParseError,
  type Breakpoint,
  type ButtonState,
  type ButtonVariant,
  type ColorBorder,
  type ColorRole,
  type ColorToken,
  type ComponentTokens,
  type ContrastPair,
  type DarkSurfaceBorder,
  type Device,
  type FocusTokens,
  type FontFamilyToken,
  type InputState,
  type RadiusToken,
  type ScaleToken,
  type ShadowToken,
  type TokenSet,
  type TypeToken,
  type TypeValue,
} from "./types.ts";

const EXPECTED_FAMILIES: Readonly<Record<string, readonly number[]>> = {
  ink: [100, 200, 300, 700, 900],
  dusk: [100, 300, 500, 700, 900],
  sage: [100, 300, 500, 700, 900],
  clay: [100, 300, 500, 700, 900],
  crimson: [100, 300, 500, 700, 900],
};

const EXPECTED_ROLES = [
  "surface",
  "surface-secondary",
  "text-primary",
  "text-secondary",
  "border",
  "status-bar",
  "system-nav-bar",
  "theme-color",
] as const;

const EXPECTED_TYPES = [
  "display-1",
  "display-2",
  "heading-1",
  "heading-2",
  "body-lg",
  "body",
  "label",
  "caption",
] as const;

const EXPECTED_SPACING = [
  "space-1",
  "space-2",
  "space-3",
  "space-4",
  "space-5",
  "space-6",
  "space-7",
  "space-8",
] as const;

const EXPECTED_SIZING = [
  "button-height",
  "input-height",
  "icon-sm",
  "icon-md",
  "icon-lg",
] as const;

const EXPECTED_RADII = ["radius-sm", "radius-md", "radius-lg", "radius-full"] as const;
const EXPECTED_SHADOWS = ["shadow-1", "shadow-2", "shadow-3", "shadow-4"] as const;
const EXPECTED_BUTTONS = [
  "Primary",
  "Secondary",
  "Outline",
  "Ghost",
  "Destructive",
] as const;
const EXPECTED_INPUTS = ["Default", "Focus", "Error", "Disabled"] as const;

const FONT_KEYS: Readonly<Record<string, string>> = {
  "Display and headings": "display",
  Body: "body",
  Monospace: "mono",
};

function fail(message: string): never {
  throw new TokenParseError(message);
}

function tableWithHeader(
  tables: readonly MarkdownTable[],
  expected: readonly string[],
  context: string,
): MarkdownTable {
  const match = tables.find(
    (table) =>
      table.headers.length === expected.length &&
      expected.every((header, index) => table.headers[index] === header),
  );
  if (!match) {
    fail(`${context} is missing the expected table (${expected.join(" | ")}).`);
  }
  return match;
}

function cell(row: readonly string[], index: number, context: string): string {
  const value = row[index];
  if (value === undefined || value.length === 0) {
    fail(`${context} has an empty cell at column ${index + 1}.`);
  }
  return value;
}

function parseBreakpoints(markdown: string): Breakpoint[] {
  const section = extractSection(markdown, "Responsive & Device Targets", 3);
  const table = tableWithHeader(
    parseTables(section, "Responsive & Device Targets"),
    ["Device class", "Breakpoint", "Input", "Layout posture"],
    "Responsive & Device Targets",
  );

  const byName = new Map<Device, Breakpoint>();
  for (const row of table.rows) {
    const label = cell(row, 0, "Responsive & Device Targets");
    const name = label.toLowerCase();
    if (!DEVICES.includes(name as Device)) {
      fail(`Unknown device class "${label}".`);
    }
    const range = cell(row, 1, "Responsive & Device Targets");
    const bounded = /^(\d+)\s*[-–]\s*(\d+)(?:\s*px)?(?:\s*\(base\))?$/u.exec(range);
    const open = /^(\d+)\s*(?:\+|px\s+and\s+up)$/u.exec(range);
    if (bounded?.[1] && bounded[2]) {
      byName.set(name as Device, {
        name: name as Device,
        min: Number(bounded[1]),
        max: Number(bounded[2]),
      });
    } else if (open?.[1]) {
      byName.set(name as Device, {
        name: name as Device,
        min: Number(open[1]),
        max: null,
      });
    } else {
      fail(`Breakpoint "${range}" for ${label} is not a declared range.`);
    }
  }

  const breakpoints = DEVICES.map((name) => {
    const breakpoint = byName.get(name);
    if (!breakpoint) {
      fail(`Responsive & Device Targets is missing ${name}.`);
    }
    return breakpoint;
  });

  for (let index = 0; index < breakpoints.length; index += 1) {
    const breakpoint = breakpoints[index];
    const previous = breakpoints[index - 1];
    if (!breakpoint) {
      fail("Device breakpoints are incomplete.");
    }
    if (index === 0) {
      if (breakpoint.min !== 0) {
        fail("Device breakpoints do not form one continuous scale.");
      }
      continue;
    }
    if (
      !previous ||
      previous.max === null ||
      breakpoint.min !== previous.max + 1
    ) {
      fail("Device breakpoints do not form one continuous scale.");
    }
  }
  if (breakpoints[breakpoints.length - 1]?.max !== null) {
    fail("The final device breakpoint must be open-ended.");
  }

  return breakpoints;
}

function parseColors(markdown: string): ColorToken[] {
  const section = extractSection(markdown, "Color Palette", 3);
  const tables = parseTables(section, "Color Palette");
  const palette = tableWithHeader(
    tables,
    ["Token", "Light", "Dark", "Role"],
    "Color Palette",
  );

  const colors: ColorToken[] = [];
  for (const row of palette.rows) {
    const name = cell(row, 0, "Color Palette");
    const light = cell(row, 1, "Color Palette");
    const dark = cell(row, 2, "Color Palette");
    const role = cell(row, 3, "Color Palette");
    const parsed = /^([a-z]+)-(\d{3})$/u.exec(name);
    if (!parsed?.[1] || !parsed[2]) {
      fail(`Colour token "${name}" does not follow the family-shade pattern.`);
    }
    if (!/^#[0-9A-F]{6}$/u.test(light) || !/^#[0-9A-F]{6}$/u.test(dark)) {
      fail(`Colour token "${name}" must declare two six-digit uppercase hex values.`);
    }
    colors.push({
      name,
      family: parsed[1],
      shade: Number(parsed[2]),
      light,
      dark,
      role,
    });
  }

  const families = [...new Set(colors.map((color) => color.family))];
  expectedNames(families, Object.keys(EXPECTED_FAMILIES), "Colour families");
  for (const [family, shades] of Object.entries(EXPECTED_FAMILIES)) {
    const declared = colors
      .filter((color) => color.family === family)
      .map((color) => color.shade);
    expectedNames(
      declared.map((shade) => `${family}-${shade}`),
      shades.map((shade) => `${family}-${shade}`),
      `Colour family "${family}"`,
    );
  }

  return colors;
}

function parseRoles(markdown: string): ColorRole[] {
  const section = extractSection(markdown, "Color Palette", 3);
  const table = tableWithHeader(
    parseTables(section, "Color Palette"),
    ["Role", "Token"],
    "Color Palette structural roles",
  );

  const roles = table.rows.map((row) => ({
    name: cell(row, 0, "Color Palette structural roles"),
    token: cell(row, 1, "Color Palette structural roles"),
  }));
  expectedNames(
    roles.map((role) => role.name),
    [...EXPECTED_ROLES],
    "Structural role mappings",
  );
  return roles;
}

function parseFonts(markdown: string): Record<string, FontFamilyToken> {
  const section = extractSection(markdown, "Typography", 3);
  const table = tableWithHeader(
    parseTables(section, "Typography"),
    ["Role", "Font", "Fallback"],
    "Typography font families",
  );

  const fonts: Record<string, FontFamilyToken> = {};
  for (const row of table.rows) {
    const label = cell(row, 0, "Typography font families");
    const family = cell(row, 1, "Typography font families");
    const fallback = cell(row, 2, "Typography font families")
      .split(",")
      .map((entry) => entry.trim())
      .filter(Boolean);
    const key = FONT_KEYS[label];
    if (!key) {
      fail(`Typography font role "${label}" is not a declared family.`);
    }
    if (fallback.length === 0) {
      fail(`Typography font "${label}" is missing a fallback stack.`);
    }
    fonts[key] = {
      key,
      label,
      family,
      fallback,
      stack: [`"${family}"`, ...fallback].join(", "),
    };
  }

  expectedNames(
    Object.keys(fonts),
    Object.keys(FONT_KEYS).map((label) => FONT_KEYS[label] ?? ""),
    "Typography font families",
  );
  return fonts;
}

function parseTypography(markdown: string, fonts: Record<string, FontFamilyToken>): TypeToken[] {
  const section = extractSection(markdown, "Typography", 3);
  const tables = parseTables(section, "Typography").filter(
    (table) =>
      table.headers[0] === "Token" &&
      table.headers.includes("Mobile") &&
      table.headers.includes("Weight") &&
      table.headers.includes("Line height") &&
      table.headers.includes("Usage"),
  );
  if (tables.length === 0) {
    fail("Typography is missing its declared type scales.");
  }

  const tokens: TypeToken[] = [];
  for (const table of tables) {
    const mobileIndex = table.headers.indexOf("Mobile");
    const tabletIndex = table.headers.indexOf("Tablet");
    const desktopIndex = table.headers.indexOf("Desktop");
    const weightIndex = table.headers.indexOf("Weight");
    const lineHeightIndex = table.headers.indexOf("Line height");
    const usageIndex = table.headers.indexOf("Usage");

    for (const row of table.rows) {
      const name = cell(row, 0, "Typography type scale");
      const weight = parseNumber(
        cell(row, weightIndex, `Typography ${name}`),
        `Typography ${name} Weight`,
      );
      const lineHeight = parseNumber(
        cell(row, lineHeightIndex, `Typography ${name}`),
        `Typography ${name} Line height`,
      );
      const mobileSize = parsePx(
        cell(row, mobileIndex, `Typography ${name}`),
        `Typography ${name} Mobile`,
      );
      const tabletSize =
        tabletIndex >= 0
          ? parsePx(cell(row, tabletIndex, `Typography ${name}`), `Typography ${name} Tablet`)
          : mobileSize;
      const desktopSize =
        desktopIndex >= 0
          ? parsePx(
              cell(row, desktopIndex, `Typography ${name}`),
              `Typography ${name} Desktop`,
            )
          : tabletSize;

      const values = {
        mobile: { size: mobileSize, weight, lineHeight },
        phablet: { size: mobileSize, weight, lineHeight },
        tablet: { size: tabletSize, weight, lineHeight },
        desktop: { size: desktopSize, weight, lineHeight },
      } satisfies Record<Device, TypeValue>;
      const font = /^(display|heading)-/u.test(name) ? "display" : "body";
      if (!fonts[font]) {
        fail(`Typography role "${name}" references missing font family "${font}".`);
      }
      tokens.push({
        name,
        font,
        values,
        usage: cell(row, usageIndex, `Typography ${name}`),
      });
    }
  }

  expectedNames(
    tokens.map((token) => token.name),
    [...EXPECTED_TYPES],
    "Typography type scale",
  );
  return tokens;
}

function parseScale(
  tables: readonly MarkdownTable[],
  expected: readonly string[],
  context: string,
): ScaleToken[] {
  const expectedSet = new Set(expected);
  const byName = new Map<string, ScaleToken>();

  for (const table of tables) {
    if (table.headers[0] !== "Token" || !table.headers.includes("Usage")) {
      continue;
    }
    const valueIndex = table.headers.indexOf("Value");
    const mobileIndex = table.headers.indexOf("Mobile");
    const tabletIndex = table.headers.indexOf("Tablet");
    const desktopIndex = table.headers.indexOf("Desktop");
    const usageIndex = table.headers.indexOf("Usage");

    if (valueIndex < 0 && mobileIndex < 0) {
      continue;
    }
    for (const row of table.rows) {
      const name = cell(row, 0, context);
      if (!expectedSet.has(name)) {
        continue;
      }
      const usage = cell(row, usageIndex, `${context} ${name}`);
      if (valueIndex >= 0) {
        const value = parsePx(cell(row, valueIndex, `${context} ${name}`), `${context} ${name}`);
        byName.set(name, {
          name,
          values: { mobile: value, phablet: value, tablet: value, desktop: value },
          usage,
        });
        continue;
      }
      const mobile = parsePx(
        cell(row, mobileIndex, `${context} ${name}`),
        `${context} ${name} Mobile`,
      );
      const tablet =
        tabletIndex >= 0
          ? parsePx(cell(row, tabletIndex, `${context} ${name}`), `${context} ${name} Tablet`)
          : mobile;
      const desktop =
        desktopIndex >= 0
          ? parsePx(cell(row, desktopIndex, `${context} ${name}`), `${context} ${name} Desktop`)
          : tablet;
      byName.set(name, {
        name,
        values: { mobile, phablet: mobile, tablet, desktop },
        usage,
      });
    }
  }

  const tokens = expected.map((name) => {
    const token = byName.get(name);
    if (!token) {
      fail(`${context} is missing its declared token "${name}".`);
    }
    return token;
  });
  return tokens;
}

function parseRadii(markdown: string): RadiusToken[] {
  const section = extractSection(markdown, "Spacing & Sizing", 3);
  const table = parseTables(section, "Spacing & Sizing").find(
    (candidate) =>
      candidate.headers[0] === "Token" &&
      candidate.headers[1] === "Value" &&
      candidate.headers[2] === "Usage" &&
      candidate.rows.some((row) => row[0]?.startsWith("radius-")),
  );
  if (!table) {
    fail("Spacing & Sizing is missing the declared radii table.");
  }
  const radii = table.rows
    .filter((row) => cell(row, 0, "Radii").startsWith("radius-"))
    .map((row) => ({
      name: cell(row, 0, "Radii"),
      value: parsePx(cell(row, 1, "Radii"), `Radii ${cell(row, 0, "Radii")}`),
      usage: cell(row, 2, "Radii"),
    }));
  expectedNames(
    radii.map((radius) => radius.name),
    [...EXPECTED_RADII],
    "Radii",
  );
  return radii;
}

function parseShadows(markdown: string): ShadowToken[] {
  const section = extractSection(markdown, "Shadows & Elevation", 3);
  const table = tableWithHeader(
    parseTables(section, "Shadows & Elevation"),
    ["Token", "Light", "Dark", "Usage"],
    "Shadows & Elevation",
  );
  const shadows = table.rows.map((row) => ({
    name: cell(row, 0, "Shadows & Elevation"),
    light: cell(row, 1, "Shadows & Elevation"),
    dark: cell(row, 2, "Shadows & Elevation"),
    usage: cell(row, 3, "Shadows & Elevation"),
  }));
  expectedNames(
    shadows.map((shadow) => shadow.name),
    [...EXPECTED_SHADOWS],
    "Shadows & Elevation",
  );
  return shadows;
}

function parseFocus(markdown: string, colors: readonly ColorToken[]): FocusTokens {
  const section = extractSection(markdown, "Accessibility", 2);
  const match = /A visible (\d+)px `([a-z]+-\d{3})` ring at (\d+)px offset/u.exec(
    section,
  );
  if (!match?.[1] || !match[2] || !match[3]) {
    fail("Accessibility must declare the focus ring width, colour, and offset.");
  }
  if (!colors.some((color) => color.name === match[2])) {
    fail(`Focus ring colour "${match[2]}" is not in the palette.`);
  }
  return {
    width: Number(match[1]),
    offset: Number(match[3]),
    color: match[2],
  };
}

function parseDarkSurfaceBorder(
  markdown: string,
  colors: readonly ColorToken[],
): DarkSurfaceBorder {
  const section = extractSection(markdown, "Shadows & Elevation", 3);
  const match = /Dark surfaces add a (\d+)px `([a-z]+-\d{3})` border/u.exec(section);
  if (!match?.[1] || !match[2]) {
    fail("Shadows & Elevation must declare the dark-surface border rule.");
  }
  if (!colors.some((color) => color.name === match[2])) {
    fail(`Dark-surface border colour "${match[2]}" is not in the palette.`);
  }
  return { width: Number(match[1]), color: match[2] };
}

function parseContrastTargets(markdown: string) {
  const section = extractSection(markdown, "Accessibility", 2);
  const match =
    /([\d.]+):1 for normal text and ([\d.]+):1 for large text/u.exec(section);
  if (!match?.[1] || !match[2]) {
    fail("Accessibility must declare the normal and large text contrast targets.");
  }
  // NFR-030 applies the WCAG 2.2 AA non-text target to the focus ring.
  return {
    normal: Number(match[1]),
    large: Number(match[2]),
    nonText: 3,
  };
}

function parseDisabledOpacity(markdown: string): number {
  const section = extractSection(markdown, "Component Tokens", 3);
  const match = /(\d+)% opacity/u.exec(section);
  if (!match?.[1]) {
    fail("Component Tokens must declare the disabled tint opacity.");
  }
  return Number(match[1]) / 100;
}

interface ParseContext {
  readonly colors: readonly ColorToken[];
  readonly roles: readonly ColorRole[];
  readonly spacing: readonly ScaleToken[];
  readonly sizing: readonly ScaleToken[];
  readonly radii: readonly RadiusToken[];
}

function hasToken(tokens: readonly { name: string }[], name: string): boolean {
  return tokens.some((token) => token.name === name);
}

function hasColor(context: ParseContext, name: string): boolean {
  return (
    context.colors.some((color) => color.name === name) ||
    context.roles.some((role) => role.name === name)
  );
}

function primitiveName(context: ParseContext, name: string): string {
  if (context.colors.some((color) => color.name === name)) {
    return name;
  }
  const role = context.roles.find((candidate) => candidate.name === name);
  if (!role) {
    fail(`Component token references unknown colour "${name}".`);
  }
  return role.token;
}

function adjacentDarker(context: ParseContext, name: string): string {
  const primitive = primitiveName(context, name);
  const color = context.colors.find((candidate) => candidate.name === primitive);
  if (!color) {
    fail(`Colour "${name}" has no primitive to derive a darker shade from.`);
  }
  const ladder = context.colors
    .filter((candidate) => candidate.family === color.family)
    .map((candidate) => candidate.shade)
    .sort((first, second) => first - second);
  const next = ladder.find((shade) => shade > color.shade);
  if (next === undefined) {
    fail(
      `Colour "${primitive}" needs an adjacent darker shade for its interaction state, but family "${color.family}" does not declare one.`,
    );
  }
  return `${color.family}-${next}`;
}

function parseButtonState(
  context: ParseContext,
  background: string | null,
  foreground: string,
  border: string | null,
  pressed: boolean,
  lighten: boolean,
): ButtonState {
  // Interaction states shift the surface rather than swapping a shade token:
  // the shade ladder inverts in dark mode, so the same token cannot be
  // "adjacent darker" in both modes. Darken most variants; lighten the
  // destructive fill, whose dark-mode text is the darker of the pair.
  const useSurface = background === null;
  const backgroundToken = useSurface ? "surface" : background;
  const magnitude = pressed ? 0.1 : 0.06;
  return {
    background: backgroundToken,
    foreground,
    border,
    backgroundDarken: useSurface
      ? pressed
        ? 0.07
        : 0.04
      : lighten
        ? -magnitude
        : magnitude,
    borderDarken: pressed ? 0.12 : 0.08,
  };
}

function parseButtons(
  table: MarkdownTable,
  context: ParseContext,
  disabledOpacity: number,
): ButtonVariant[] {
  const backgroundIndex = table.headers.indexOf("Background");
  const textIndex = table.headers.indexOf("Text");
  const borderIndex = table.headers.indexOf("Border");
  const radiusIndex = table.headers.indexOf("Radius");
  const heightIndex = table.headers.indexOf("Height");
  const paddingIndex = table.headers.indexOf("Padding");

  const variants = table.rows.map((row) => {
    const name = cell(row, 0, "Component Tokens buttons");
    const backgroundCell = cell(row, backgroundIndex, `Button ${name}`);
    const foreground = cell(row, textIndex, `Button ${name}`);
    const borderCell = cell(row, borderIndex, `Button ${name}`);
    const radius = cell(row, radiusIndex, `Button ${name}`);
    const height = heightIndex >= 0 ? cell(row, heightIndex, `Button ${name}`) : "button-height";
    const padding =
      paddingIndex >= 0
        ? cell(row, paddingIndex, `Button ${name}`).split(/\s+/u).filter(Boolean)
        : ["space-3", "space-5"];

    const background = backgroundCell === "transparent" ? null : backgroundCell;
    if (background !== null && !hasColor(context, background)) {
      fail(`Button ${name} background "${background}" is not a colour token.`);
    }
    if (!hasColor(context, foreground)) {
      fail(`Button ${name} text "${foreground}" is not a colour token.`);
    }
    if (padding.length !== 2 || !padding[0] || !padding[1]) {
      fail(`Button ${name} padding must name a block and an inline spacing token.`);
    }
    if (!hasToken(context.spacing, padding[0]) || !hasToken(context.spacing, padding[1])) {
      fail(`Button ${name} padding references an unknown spacing token.`);
    }
    if (!hasToken(context.radii, radius)) {
      fail(`Button ${name} radius "${radius}" is not a radius token.`);
    }
    if (!hasToken(context.sizing, height)) {
      fail(`Button ${name} height "${height}" is not a sizing token.`);
    }

    let border: ColorBorder | null = null;
    if (borderCell !== "none") {
      const match = /^([\d.]+)px `?([a-z]+-\d{3})`?$/u.exec(borderCell);
      if (!match?.[1] || !match[2]) {
        fail(`Button ${name} border "${borderCell}" is not "none" or a width and colour.`);
      }
      if (!hasColor(context, match[2])) {
        fail(`Button ${name} border colour "${match[2]}" is not a colour token.`);
      }
      border = { width: Number(match[1]), color: match[2] };
    }

    const borderColor = border?.color ?? null;
    return {
      name,
      background,
      foreground,
      border,
      radius,
      height,
      paddingBlock: padding[0],
      paddingInline: padding[1],
      hover: parseButtonState(
        context,
        background,
        foreground,
        borderColor,
        false,
        name === "Destructive",
      ),
      pressed: parseButtonState(
        context,
        background,
        foreground,
        borderColor,
        true,
        name === "Destructive",
      ),
      disabled: {
        background,
        opacity: disabledOpacity,
      },
    } satisfies ButtonVariant;
  });

  expectedNames(
    variants.map((variant) => variant.name),
    [...EXPECTED_BUTTONS],
    "Component Tokens button variants",
  );
  return variants;
}

function parseInputs(table: MarkdownTable, context: ParseContext): InputState[] {
  const states = table.rows.map((row) => {
    const name = cell(row, 0, "Component Tokens inputs");
    const border = cell(row, 1, `Input ${name}`);
    const background = cell(row, 2, `Input ${name}`);
    const text = cell(row, 3, `Input ${name}`);
    for (const [label, value] of [
      ["border", border],
      ["background", background],
      ["text", text],
    ] as const) {
      if (!hasColor(context, value)) {
        fail(`Input ${name} ${label} "${value}" is not a colour token.`);
      }
    }
    return { name, border, background, text } satisfies InputState;
  });

  expectedNames(
    states.map((state) => state.name),
    [...EXPECTED_INPUTS],
    "Component Tokens input states",
  );
  return states;
}

function parseComponents(markdown: string, context: ParseContext): ComponentTokens {
  const section = extractSection(markdown, "Component Tokens", 3);
  const tables = parseTables(section, "Component Tokens");
  const buttonTable = tables.find(
    (table) =>
      table.headers[0] === "Variant" &&
      table.headers.includes("Background") &&
      table.headers.includes("Text") &&
      table.headers.includes("Border") &&
      table.headers.includes("Radius"),
  );
  if (!buttonTable) {
    fail("Component Tokens is missing its declared button variant table.");
  }
  const inputTable = tableWithHeader(
    tables,
    ["Input state", "Border", "Background", "Text"],
    "Component Tokens inputs",
  );
  if (!hasToken(context.sizing, "input-height")) {
    fail("Component tokens need the declared input-height sizing token.");
  }
  if (!hasToken(context.radii, "radius-md")) {
    fail("Component tokens need the declared radius-md token.");
  }
  const disabledOpacity = parseDisabledOpacity(markdown);

  return {
    buttons: parseButtons(buttonTable, context, disabledOpacity),
    inputs: parseInputs(inputTable, context),
    inputHeight: "input-height",
    inputRadius: "radius-md",
    disabledOpacity,
  };
}

function buildContrastPairs(
  roles: readonly ColorRole[],
  components: ComponentTokens,
  focus: FocusTokens,
  targets: { readonly normal: number; readonly nonText: number },
): ContrastPair[] {
  const role = (name: string): string => {
    if (!roles.some((candidate) => candidate.name === name)) {
      fail(`Contrast check needs the structural role "${name}".`);
    }
    return name;
  };

  const pairs: ContrastPair[] = [];
  for (const variant of components.buttons) {
    pairs.push({
      name: `${variant.name} button`,
      foreground: variant.foreground,
      background: variant.background ?? role("surface"),
      target: targets.normal,
      exempt: false,
    });
    for (const [stateName, state] of [
      ["hover", variant.hover],
      ["pressed", variant.pressed],
    ] as const) {
      pairs.push({
        name: `${variant.name} button (${stateName})`,
        foreground: state.foreground,
        background: state.background ?? role("surface"),
        target: targets.normal,
        exempt: false,
        backgroundDarken: state.backgroundDarken,
      });
    }
    pairs.push({
      name: `${variant.name} button (disabled)`,
      foreground: variant.foreground,
      background: variant.background ?? role("surface"),
      target: targets.normal,
      exempt: true,
    });
  }
  for (const state of components.inputs) {
    pairs.push({
      name: `${state.name} input`,
      foreground: state.text,
      background: state.background,
      target: targets.normal,
      exempt: state.name === "Disabled",
    });
  }
  pairs.push(
    {
      name: "Primary text on surface",
      foreground: role("text-primary"),
      background: role("surface"),
      target: targets.normal,
      exempt: false,
    },
    {
      name: "Primary text on secondary surface",
      foreground: role("text-primary"),
      background: role("surface-secondary"),
      target: targets.normal,
      exempt: false,
    },
    {
      name: "Secondary text on surface",
      foreground: role("text-secondary"),
      background: role("surface"),
      target: targets.normal,
      exempt: false,
    },
    {
      name: "Secondary text on secondary surface",
      foreground: role("text-secondary"),
      background: role("surface-secondary"),
      target: targets.normal,
      exempt: false,
    },
    {
      name: "Focus ring on surface",
      foreground: focus.color,
      background: role("surface"),
      target: targets.nonText,
      exempt: false,
    },
  );
  return pairs;
}

/** Parse the complete token surface from the branding document. */
export function parseBranding(markdown: string): TokenSet {
  const breakpoints = parseBreakpoints(markdown);
  const colors = parseColors(markdown);
  const roles = parseRoles(markdown);
  const fonts = parseFonts(markdown);
  const typography = parseTypography(markdown, fonts);
  const spacingSection = extractSection(markdown, "Spacing & Sizing", 3);
  const spacingTables = parseTables(spacingSection, "Spacing & Sizing");
  const spacing = parseScale(spacingTables, [...EXPECTED_SPACING], "Spacing");
  const sizing = parseScale(spacingTables, [...EXPECTED_SIZING], "Sizing");
  const radii = parseRadii(markdown);
  const shadows = parseShadows(markdown);
  const focus = parseFocus(markdown, colors);
  const darkSurfaceBorder = parseDarkSurfaceBorder(markdown, colors);
  const contrastTargets = parseContrastTargets(markdown);

  const context: ParseContext = { colors, roles, spacing, sizing, radii };
  const components = parseComponents(markdown, context);
  const source: ContrastSource = { colors, roles, targets: contrastTargets };
  const contrast = evaluateContrast(
    source,
    buildContrastPairs(roles, components, focus, contrastTargets),
  );

  return {
    breakpoints,
    colors,
    roles,
    fonts,
    typography,
    spacing,
    sizing,
    radii,
    shadows,
    focus,
    darkSurfaceBorder,
    contrastTargets,
    components,
    contrast,
  };
}

export function defaultBrandingPath(): string {
  return resolve(
    fileURLToPath(new URL("../../../../", import.meta.url)),
    "docs/Umbra/branding.md",
  );
}

export function loadTokenSet(brandingPath = defaultBrandingPath()): TokenSet {
  let markdown: string;
  try {
    markdown = readFileSync(brandingPath, "utf8");
  } catch {
    throw new TokenParseError(`Cannot read branding document at ${brandingPath}.`);
  }
  return parseBranding(markdown);
}
