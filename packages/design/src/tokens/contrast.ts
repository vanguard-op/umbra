import type {
  ColorRole,
  ColorToken,
  ContrastPair,
  ContrastResult,
  ContrastTargets,
  Mode,
} from "./types.ts";
import { TokenParseError } from "./types.ts";
import { resolveColorToken } from "./resolve.ts";

export interface ContrastSource {
  readonly colors: readonly ColorToken[];
  readonly roles: readonly ColorRole[];
  readonly targets: ContrastTargets;
}

interface Rgb {
  readonly r: number;
  readonly g: number;
  readonly b: number;
}

function parseHex(value: string): Rgb {
  const match = /^#([0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})$/u.exec(value.trim());
  if (!match?.[1]) {
    throw new TokenParseError(`Contrast check received a non-hex colour "${value}".`);
  }
  const hex = match[1];
  return {
    r: Number.parseInt(hex.slice(0, 2), 16),
    g: Number.parseInt(hex.slice(2, 4), 16),
    b: Number.parseInt(hex.slice(4, 6), 16),
  };
}

function linearChannel(channel: number): number {
  const value = channel / 255;
  return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
}

function relativeLuminance(value: string): number {
  const { r, g, b } = parseHex(value);
  return (
    0.2126 * linearChannel(r) +
    0.7152 * linearChannel(g) +
    0.0722 * linearChannel(b)
  );
}

/** WCAG 2.2 relative luminance contrast ratio. */
export function contrastRatio(foreground: string, background: string): number {
  const first = relativeLuminance(foreground);
  const second = relativeLuminance(background);
  return (Math.max(first, second) + 0.05) / (Math.min(first, second) + 0.05);
}

/**
 * WCAG large text is 18.66px bold or 24px regular. The device class is the one
 * whose declared type value is being tested; callers pass that rendered size.
 */
export function isLargeText(size: number, weight: number): boolean {
  return size >= 24 || (size >= 18.66 && weight >= 700);
}

function primitiveFor(source: ContrastSource, name: string): ColorToken {
  return resolveColorToken(source.colors, source.roles, name);
}

export function colorValue(
  source: ContrastSource,
  name: string,
  mode: Mode,
): string {
  return primitiveFor(source, name)[mode];
}

/**
 * Shift a colour toward black (positive amount) or white (negative amount),
 * matching the generated interaction-state tokens.
 */
export function darkenColor(value: string, amount: number): string {
  if (amount === 0) {
    return value;
  }
  const { r, g, b } = parseHex(value);
  const target = amount > 0 ? 0 : 255;
  const weight = Math.abs(amount);
  const channel = (input: number) =>
    Math.round(input * (1 - weight) + target * weight)
      .toString(16)
      .padStart(2, "0")
      .toUpperCase();
  return `#${channel(r)}${channel(g)}${channel(b)}`;
}

/**
 * Evaluate the pairs the component and structural tables declare. Every pair is
 * tested in both modes; disabled pairs are reported as exempt instead of being
 * dropped, which keeps the check honest about what it skipped.
 */
export function evaluateContrast(
  source: ContrastSource,
  pairs: readonly ContrastPair[],
): ContrastResult[] {
  const results: ContrastResult[] = [];

  for (const pair of pairs) {
    for (const mode of ["light", "dark"] as const) {
      const foreground = colorValue(source, pair.foreground, mode);
      const background = darkenColor(
        colorValue(source, pair.background, mode),
        pair.backgroundDarken ?? 0,
      );
      const ratio = contrastRatio(foreground, background);
      const rounded = Math.round(ratio * 100) / 100;
      const status = pair.exempt
        ? "exempt"
        : ratio >= pair.target
          ? "pass"
          : "fail";

      results.push({
        ...pair,
        mode,
        ratio: rounded,
        status,
      });

      if (status === "fail") {
        throw new TokenParseError(
          `Contrast ${pair.name} fails in ${mode}: ${pair.foreground} on ${pair.background} is ${rounded}:1, target ${pair.target}:1.`,
        );
      }
    }
  }

  return results;
}
