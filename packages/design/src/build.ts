import { mkdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

import { renderCss } from "./generators/css.ts";
import { renderDart } from "./generators/dart.ts";
import { renderTokensJson } from "./generators/tokens-json.ts";
import type { TokenSet } from "./tokens/types.ts";

export interface TokenArtifacts {
  readonly "css/tokens.css": string;
  readonly "tokens.json": string;
  readonly "dart/umbra_tokens.dart": string;
}

export function packageRoot(): string {
  return fileURLToPath(new URL("..", import.meta.url));
}

export function distRoot(root = packageRoot()): string {
  return join(root, "dist");
}

/** Pure rendering step: no filesystem state and no timestamps. */
export function generateArtifacts(tokenSet: TokenSet): TokenArtifacts {
  return {
    "css/tokens.css": renderCss(tokenSet),
    "tokens.json": renderTokensJson(tokenSet),
    "dart/umbra_tokens.dart": renderDart(tokenSet),
  };
}

export function writeArtifacts(
  tokenSet: TokenSet,
  root = packageRoot(),
): TokenArtifacts {
  const artifacts = generateArtifacts(tokenSet);
  const output = distRoot(root);
  rmSync(output, { recursive: true, force: true });
  for (const [path, contents] of Object.entries(artifacts)) {
    const destination = join(output, path);
    mkdirSync(dirname(destination), { recursive: true });
    writeFileSync(destination, contents, "utf8");
  }
  return artifacts;
}
