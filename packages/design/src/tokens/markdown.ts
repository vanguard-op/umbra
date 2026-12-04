import { TokenParseError } from "./types.ts";

export interface MarkdownTable {
  readonly headers: readonly string[];
  readonly rows: readonly (readonly string[])[];
}

function fail(message: string): never {
  throw new TokenParseError(message);
}

/**
 * Return one heading's body. The anchor is matched exactly so a renamed section
 * fails the build instead of silently selecting a neighbouring section.
 */
export function extractSection(
  markdown: string,
  heading: string,
  level: 2 | 3,
): string {
  const lines = markdown.split(/\r?\n/u);
  const marker = `${"#".repeat(level)} ${heading}`;
  const start = lines.findIndex((line) => line.trim() === marker);
  if (start < 0) {
    fail(`Missing required section "${marker}".`);
  }

  let end = lines.length;
  for (let index = start + 1; index < lines.length; index += 1) {
    const line = lines[index] ?? "";
    if (/^#{1,3}\s/u.test(line)) {
      end = index;
      break;
    }
  }
  return lines.slice(start + 1, end).join("\n");
}

function cells(line: string): string[] {
  const trimmed = line.trim();
  if (!trimmed.startsWith("|") || !trimmed.endsWith("|")) {
    return fail(`Unreadable table row: ${line}`);
  }
  return trimmed
    .slice(1, -1)
    .split("|")
    .map((cell) => cell.trim().replaceAll("`", ""));
}

function isSeparator(line: string): boolean {
  const row = cells(line);
  return row.length > 0 && row.every((cell) => /^:?-{3,}:?$/u.test(cell));
}

/** Parse every pipe table inside a section, preserving specification order. */
export function parseTables(section: string, sectionName: string): MarkdownTable[] {
  const lines = section.split(/\r?\n/u);
  const tables: MarkdownTable[] = [];

  for (let index = 0; index < lines.length; index += 1) {
    const line = lines[index] ?? "";
    if (!line.trim().startsWith("|")) {
      continue;
    }
    const headerLine = line;
    const separatorLine = lines[index + 1] ?? "";
    if (!separatorLine.trim().startsWith("|") || !isSeparator(separatorLine)) {
      fail(`Table in "${sectionName}" is missing its header separator.`);
    }

    const headers = cells(headerLine);
    const rows: string[][] = [];
    index += 2;
    for (; index < lines.length; index += 1) {
      const rowLine = lines[index] ?? "";
      if (!rowLine.trim().startsWith("|")) {
        index -= 1;
        break;
      }
      const row = cells(rowLine);
      if (row.length !== headers.length) {
        fail(
          `Table in "${sectionName}" has ${row.length} cells where the header has ${headers.length}: ${rowLine}`,
        );
      }
      rows.push(row);
    }
    tables.push({ headers, rows });
  }

  return tables;
}

export function parsePx(value: string, context: string): number {
  const match = /^(\d+(?:\.\d+)?)px$/u.exec(value.trim());
  if (!match?.[1]) {
    fail(`${context} must be a px value, received "${value}".`);
  }
  return Number(match[1]);
}

export function parseNumber(value: string, context: string): number {
  const normalized = value.trim();
  if (!/^\d+(?:\.\d+)?$/u.test(normalized)) {
    fail(`${context} must be numeric, received "${value}".`);
  }
  return Number(normalized);
}

export function expectedNames(
  actual: readonly string[],
  expected: readonly string[],
  context: string,
): void {
  const actualSet = new Set(actual);
  const missing = expected.filter((name) => !actualSet.has(name));
  const unexpected = actual.filter((name) => !expected.includes(name));
  if (missing.length > 0) {
    fail(`${context} is missing: ${missing.join(", ")}.`);
  }
  if (unexpected.length > 0) {
    fail(`${context} has undeclared entries: ${unexpected.join(", ")}.`);
  }
  if (actualSet.size !== actual.length) {
    fail(`${context} declares a duplicate entry.`);
  }
}
