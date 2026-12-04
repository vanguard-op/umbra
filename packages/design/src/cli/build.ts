import { writeArtifacts } from "../build.ts";
import { loadTokenSet } from "../tokens/parse.ts";

const tokenSet = loadTokenSet();
const artifacts = writeArtifacts(tokenSet);

const colourCount = tokenSet.colors.length * 2;
const passed = tokenSet.contrast.filter((pair) => pair.status === "pass").length;
const exempt = tokenSet.contrast.filter((pair) => pair.status === "exempt").length;

process.stdout.write(
  [
    "Generated design tokens from docs/Umbra/branding.md.",
    `  colours: ${colourCount} mode values across ${tokenSet.colors.length} tokens`,
    `  type roles: ${tokenSet.typography.length} x ${tokenSet.breakpoints.length} devices`,
    `  contrast: ${passed} pairs pass, ${exempt} exempt`,
    ...Object.keys(artifacts).map((path) => `  dist/${path}`),
    "",
  ].join("\n"),
);
