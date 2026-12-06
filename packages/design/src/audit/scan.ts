import { readFileSync, readdirSync } from "node:fs";
import { extname, join, relative, resolve, sep } from "node:path";

export interface AuditFinding {
  readonly file: string;
  readonly line: number;
  readonly column: number;
  readonly literal: string;
  readonly kind: string;
  readonly tokens: readonly string[];
  readonly resolved: boolean;
}

export interface AuditOptions {
  readonly root: string;
  readonly tokensPath: string;
  readonly roots?: readonly string[];
}

interface TokensDocument {
  readonly colors: {
    readonly primitives: readonly {
      readonly name: string;
      readonly light: string;
      readonly dark: string;
    }[];
    readonly roles: readonly {
      readonly name: string;
      readonly token: string;
      readonly light: string;
      readonly dark: string;
    }[];
  };
  readonly spacing: readonly {
    readonly name: string;
    readonly values: Readonly<Record<string, number>>;
  }[];
  readonly sizing: readonly {
    readonly name: string;
    readonly values: Readonly<Record<string, number>>;
  }[];
  readonly radii: readonly { readonly name: string; readonly value: number }[];
  readonly typography: readonly {
    readonly name: string;
    readonly values: Readonly<Record<string, { readonly size: number }>>;
  }[];
  readonly breakpoints: Readonly<
    Record<string, { readonly min: number; readonly max: number | null }>
  >;
  readonly shadows: readonly {
    readonly name: string;
    readonly light: string;
    readonly dark: string;
    readonly darkElevated: string;
  }[];
  readonly focus: {
    readonly width: number;
    readonly offset: number;
    readonly color: string;
  };
  readonly darkSurfaceBorder: { readonly width: number; readonly color: string };
  readonly components: {
    readonly buttons: readonly {
      readonly name: string;
      readonly border: { readonly width: number; readonly color: string } | null;
    }[];
  };
}

const SCAN_EXTENSIONS = new Set([
  ".css",
  ".scss",
  ".ts",
  ".tsx",
  ".js",
  ".jsx",
  ".dart",
]);

const IGNORED_DIRECTORIES = new Set([
  "node_modules",
  ".next",
  ".git",
  "dist",
  "build",
  "coverage",
  ".dart_tool",
  "test",
  "tests",
  "integration_test",
]);

const GENERATED_DART_MIRROR = "apps/mobile/lib/theme/generated/umbra_tokens.dart";

interface LiteralMatch {
  readonly start: number;
  readonly end: number;
  readonly literal: string;
  readonly kind: string;
}

function addToken(
  map: Map<string, string[]>,
  value: string,
  token: string,
): void {
  const key = value.trim();
  if (!key) {
    return;
  }
  const current = map.get(key) ?? [];
  if (!current.includes(token)) {
    current.push(token);
  }
  map.set(key, current);
}

function normalizeShadow(value: string): string {
  return value
    .replace(/\s+/gu, " ")
    .replace(/\s*,\s*/gu, ", ")
    .trim();
}

function tokenMaps(tokens: TokensDocument) {
  const hex = new Map<string, string[]>();
  for (const color of tokens.colors.primitives) {
    addToken(hex, color.light.toUpperCase(), `${color.name} (light)`);
    addToken(hex, color.dark.toUpperCase(), `${color.name} (dark)`);
  }
  for (const role of tokens.colors.roles) {
    addToken(hex, role.light.toUpperCase(), `${role.name} (light)`);
    addToken(hex, role.dark.toUpperCase(), `${role.name} (dark)`);
  }

  const px = new Map<string, string[]>();
  for (const token of [...tokens.spacing, ...tokens.sizing]) {
    for (const value of Object.values(token.values)) {
      addToken(px, `${value}px`, token.name);
    }
  }
  for (const token of tokens.radii) {
    addToken(px, `${token.value}px`, token.name);
  }
  for (const token of tokens.typography) {
    for (const [device, value] of Object.entries(token.values)) {
      addToken(px, `${value.size}px`, `${token.name}@${device}`);
    }
  }
  for (const [device, breakpoint] of Object.entries(tokens.breakpoints)) {
    addToken(px, `${breakpoint.min}px`, `breakpoint-${device}`);
  }
  addToken(px, `${tokens.focus.width}px`, "focus-width");
  addToken(px, `${tokens.focus.offset}px`, "focus-offset");
  addToken(px, `${tokens.darkSurfaceBorder.width}px`, "dark-surface-border-width");
  for (const button of tokens.components.buttons) {
    if (button.border) {
      addToken(px, `${button.border.width}px`, `${button.name} border-width`);
    }
  }

  const shadows = new Map<string, string[]>();
  for (const shadow of tokens.shadows) {
    addToken(shadows, normalizeShadow(shadow.light), `${shadow.name} (light)`);
    addToken(shadows, normalizeShadow(shadow.dark), `${shadow.name} (dark)`);
    addToken(
      shadows,
      normalizeShadow(shadow.darkElevated),
      `${shadow.name} (dark elevated)`,
    );
  }

  return { hex, px, shadows };
}

function matches(line: string, pattern: RegExp, kind: string): LiteralMatch[] {
  const found: LiteralMatch[] = [];
  pattern.lastIndex = 0;
  for (const match of line.matchAll(pattern)) {
    const text = match[0];
    const index = match.index ?? 0;
    if (!text) {
      continue;
    }
    found.push({
      start: index,
      end: index + text.length,
      literal: text,
      kind,
    });
  }
  return found;
}

function overlaps(first: LiteralMatch, second: LiteralMatch): boolean {
  return first.start < second.end && second.start < first.end;
}

function mergeMatches(found: readonly LiteralMatch[]): LiteralMatch[] {
  const ordered = [...found].sort((first, second) => {
    const length = second.literal.length - first.literal.length;
    return length !== 0 ? length : first.start - second.start;
  });
  const accepted: LiteralMatch[] = [];
  for (const candidate of ordered) {
    if (!accepted.some((existing) => overlaps(candidate, existing))) {
      accepted.push(candidate);
    }
  }
  return accepted.sort((first, second) => first.start - second.start);
}

function hasNumericLiteral(value: string): boolean {
  return /(?<![\w.])\d+(?:\.\d+)?/u.test(value);
}

function insetMatches(line: string): LiteralMatch[] {
  const found: LiteralMatch[] = [];
  for (const match of line.matchAll(
    /\bEdgeInsets(?:\.(?:all|symmetric|only|fromLTRB))?\(([^)]*)\)/gu,
  )) {
    const args = match[1] ?? "";
    if (!hasNumericLiteral(args)) {
      continue;
    }
    const index = match.index ?? 0;
    found.push({
      start: index,
      end: index + match[0].length,
      literal: match[0],
      kind: "dart-insets",
    });
  }
  return found;
}

function literalMatches(line: string): LiteralMatch[] {
  const found: LiteralMatch[] = [
    ...matches(line, /#[0-9A-Fa-f]{3,8}\b/gu, "raw-hex"),
    ...matches(line, /\b(?:rgba?|hsla?)\([^)]*\)/gu, "colour-function"),
    ...matches(line, /\b\d+(?:\.\d+)?(?:px|rem)\b/gu, "px-size"),
    ...matches(line, /\bColor\(\s*0x[0-9A-Fa-f]{6,8}\s*\)/gu, "dart-colour"),
    ...matches(line, /\bfontSize\s*:\s*\d+(?:\.\d+)?/gu, "dart-font-size"),
    ...insetMatches(line),
    ...matches(
      line,
      /\bSizedBox\(\s*(?:height|width)\s*:\s*\d+(?:\.\d+)?/gu,
      "dart-sized-box",
    ),
    ...matches(
      line,
      /\bBorderRadius(?:\.(?:circular|all))?\(\s*\d+(?:\.\d+)?/gu,
      "dart-radius",
    ),
    ...matches(line, /\bRadius\.circular\(\s*\d+(?:\.\d+)?/gu, "dart-radius"),
    ...matches(line, /\bBoxShadow\(/gu, "dart-shadow"),
  ];

  for (const match of line.matchAll(/(?:box-shadow|boxShadow)\s*:\s*([^;}\n]+)/gu)) {
    const value = match[1]
      ?.trim()
      .replace(/^["'`]/u, "")
      .replace(/["'`,]+$/u, "")
      .trim();
    if (
      value &&
      !/^\[/u.test(value) &&
      !value.includes("BoxShadow(") &&
      !value.includes("var(") &&
      !value.includes("shadows.") &&
      !/^(?:context|theme|tokens)\./u.test(value)
    ) {
      const start = (match.index ?? 0) + match[0].indexOf(match[1] ?? value);
      found.push({
        start,
        end: start + value.length,
        literal: value,
        kind: "css-shadow",
      });
    }
  }

  return mergeMatches(found);
}

function resolveTokens(
  match: LiteralMatch,
  maps: ReturnType<typeof tokenMaps>,
): string[] {
  if (match.kind === "raw-hex") {
    return maps.hex.get(match.literal.toUpperCase()) ?? [];
  }
  if (match.kind === "px-size") {
    return maps.px.get(match.literal.toLowerCase()) ?? [];
  }
  if (match.kind === "dart-colour") {
    const hex = /0x([0-9A-Fa-f]{6,8})/u.exec(match.literal)?.[1];
    if (!hex) {
      return [];
    }
    const rgb = hex.slice(-6).toUpperCase();
    return maps.hex.get(`#${rgb}`) ?? [];
  }
  if (match.kind === "dart-font-size") {
    const value = /\d+(?:\.\d+)?/u.exec(match.literal)?.[0];
    return value ? maps.px.get(`${value}px`) ?? [] : [];
  }
  if (
    match.kind === "dart-insets" ||
    match.kind === "dart-sized-box" ||
    match.kind === "dart-radius"
  ) {
    const value = /\d+(?:\.\d+)?/u.exec(match.literal)?.[0];
    return value ? maps.px.get(`${value}px`) ?? [] : [];
  }
  if (match.kind === "css-shadow") {
    return maps.shadows.get(normalizeShadow(match.literal)) ?? [];
  }
  if (match.kind === "dart-shadow") {
    return maps.shadows.get(normalizeShadow(match.literal)) ?? [];
  }
  return [];
}

function collectFiles(root: string, target: string): string[] {
  const absolute = resolve(root, target);
  const files: string[] = [];

  const walk = (directory: string): void => {
    let entries;
    try {
      entries = readdirSync(directory, { withFileTypes: true });
    } catch {
      return;
    }
    entries.sort((first, second) => first.name.localeCompare(second.name));
    for (const entry of entries) {
      if (entry.isDirectory()) {
        if (!IGNORED_DIRECTORIES.has(entry.name)) {
          walk(join(directory, entry.name));
        }
        continue;
      }
      if (!entry.isFile() || !SCAN_EXTENSIONS.has(extname(entry.name))) {
        continue;
      }
      const path = join(directory, entry.name);
      const repoRelative = relative(root, path).split(sep).join("/");
      if (repoRelative === GENERATED_DART_MIRROR) {
        continue;
      }
      files.push(path);
    }
  };

  walk(absolute);
  return files;
}

/** Scan the consuming app sources for values that belong in the token layer. */
export function auditProject(options: AuditOptions): AuditFinding[] {
  const tokens = JSON.parse(
    readFileSync(options.tokensPath, "utf8"),
  ) as TokensDocument;
  const maps = tokenMaps(tokens);
  const roots = options.roots ?? ["apps/web", "apps/admin", "apps/mobile"];
  const findings: AuditFinding[] = [];

  for (const target of roots) {
    for (const file of collectFiles(options.root, target)) {
      const lines = readFileSync(file, "utf8").split(/\r?\n/u);
      lines.forEach((line, index) => {
        for (const match of literalMatches(line)) {
          const resolved = resolveTokens(match, maps);
          findings.push({
            file: relative(options.root, file).split(sep).join("/"),
            line: index + 1,
            column: match.start + 1,
            literal: match.literal,
            kind: match.kind,
            tokens: resolved,
            resolved: resolved.length > 0,
          });
        }
      });
    }
  }

  return findings.sort((first, second) => {
    if (first.file !== second.file) {
      return first.file.localeCompare(second.file);
    }
    if (first.line !== second.line) {
      return first.line - second.line;
    }
    return first.column - second.column;
  });
}

export function formatFinding(finding: AuditFinding): string {
  const token =
    finding.tokens.length > 0 ? finding.tokens.join(", ") : "no declared token";
  return `${finding.file}:${finding.line}:${finding.column} ${finding.kind} "${finding.literal}" -> ${token}`;
}
