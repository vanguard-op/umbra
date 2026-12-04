import { existsSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { auditProject, formatFinding } from "./scan.ts";

function argument(name: string): string | undefined {
  const index = process.argv.indexOf(name);
  return index >= 0 ? process.argv[index + 1] : undefined;
}

const packageRoot = fileURLToPath(new URL("../..", import.meta.url));
const repoRoot = resolve(packageRoot, "../..");
const root = resolve(argument("--root") ?? repoRoot);
const tokensPath = resolve(
  argument("--tokens") ?? resolve(packageRoot, "dist/tokens.json"),
);

if (!existsSync(tokensPath)) {
  process.stderr.write(
    `Token audit needs ${tokensPath}. Run pnpm --filter @umbra/design build first.\n`,
  );
  process.exit(2);
}

const findings = auditProject({ root, tokensPath });
if (findings.length === 0) {
  process.stdout.write("Token audit clean.\n");
  process.exit(0);
}

for (const finding of findings) {
  process.stdout.write(`${formatFinding(finding)}\n`);
}
process.stderr.write(
  `${findings.length} inlined design value${findings.length === 1 ? "" : "s"} found.\n`,
);
process.exit(1);
