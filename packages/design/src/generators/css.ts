import { DEVICES, type ButtonVariant, type Device, type TokenSet } from "../tokens/types.ts";
import { cssStem } from "./naming.ts";

function ref(tokenName: string): string {
  return `var(--umbra-${cssStem(tokenName)})`;
}

function sizeRef(tokenName: string): string {
  return `var(--umbra-size-${cssStem(tokenName)})`;
}

function px(value: number): string {
  return `${value}px`;
}

function number(value: number): string {
  return String(value);
}

function themeColor(name: string): string {
  return `--color-${cssStem(name)}: ${ref(name)};`;
}

function themeSpacing(name: string, stem: string): string {
  return `--spacing-${name}: ${ref(stem)};`;
}

function declaration(indent: string, name: string, value: string): string {
  return `${indent}${name}: ${value};`;
}

function colorDeclarations(
  tokenSet: TokenSet,
  mode: "light" | "dark",
  indent: string,
): string[] {
  return tokenSet.colors.map((color) =>
    declaration(indent, `--umbra-${cssStem(color.name)}`, color[mode]),
  );
}

function roleDeclarations(tokenSet: TokenSet, indent: string): string[] {
  return tokenSet.roles.map((role) =>
    declaration(indent, `--umbra-${cssStem(role.name)}`, ref(role.token)),
  );
}

function shadowDeclarations(
  tokenSet: TokenSet,
  mode: "light" | "dark",
  indent: string,
  composed: boolean,
): string[] {
  const border = tokenSet.darkSurfaceBorder;
  return tokenSet.shadows.map((shadow) => {
    const value =
      mode === "dark" && composed
        ? `${shadow.dark}, 0 0 0 ${px(border.width)} ${ref(border.color)}`
        : shadow[mode];
    return declaration(indent, `--umbra-${cssStem(shadow.name)}`, value);
  });
}

function typeDeclarations(
  tokenSet: TokenSet,
  device: Device,
  indent: string,
): string[] {
  const lines: string[] = [];
  for (const token of tokenSet.typography) {
    const value = token.values[device];
    lines.push(
      declaration(indent, `--umbra-type-${cssStem(token.name)}-size`, px(value.size)),
      declaration(
        indent,
        `--umbra-type-${cssStem(token.name)}-line-height`,
        number(value.lineHeight),
      ),
      declaration(
        indent,
        `--umbra-type-${cssStem(token.name)}-weight`,
        number(value.weight),
      ),
      declaration(
        indent,
        `--umbra-type-${cssStem(token.name)}-family`,
        ref(`font-${token.font}`),
      ),
    );
  }
  return lines;
}

function scaleDeclarations(
  tokenSet: TokenSet,
  device: Device,
  kind: "space" | "size",
  indent: string,
): string[] {
  const tokens = kind === "space" ? tokenSet.spacing : tokenSet.sizing;
  return tokens.map((token) => {
    const suffix =
      kind === "space" ? token.name.replace(/^space-/u, "") : token.name;
    return declaration(
      indent,
      `--umbra-${kind === "space" ? "space" : "size"}-${suffix}`,
      px(token.values[device]),
    );
  });
}

function componentColor(value: string | null, darken = 0): string {
  if (value === null) {
    return "transparent";
  }
  if (darken === 0) {
    return ref(value);
  }
  const weight = Math.abs(darken) * 100;
  const toward = darken > 0 ? "black" : "white";
  return `color-mix(in srgb, ${ref(value)} ${number(100 - weight)}%, ${toward})`;
}

function borderColor(value: string | null, darken = 0): string {
  return componentColor(value, darken);
}

function buttonDeclarations(variant: ButtonVariant, indent: string): string[] {
  const stem = cssStem(variant.name.toLowerCase());
  const border = variant.border;
  const lines = [
    declaration(indent, `--umbra-button-${stem}-background`, componentColor(variant.background)),
    declaration(indent, `--umbra-button-${stem}-foreground`, ref(variant.foreground)),
    declaration(
      indent,
      `--umbra-button-${stem}-border-color`,
      borderColor(border?.color ?? null),
    ),
    declaration(
      indent,
      `--umbra-button-${stem}-border-width`,
      px(border?.width ?? 0),
    ),
    declaration(indent, `--umbra-button-${stem}-radius`, ref(variant.radius)),
    declaration(indent, `--umbra-button-${stem}-height`, sizeRef(variant.height)),
    declaration(indent, `--umbra-button-${stem}-padding-block`, ref(variant.paddingBlock)),
    declaration(indent, `--umbra-button-${stem}-padding-inline`, ref(variant.paddingInline)),
    declaration(
      indent,
      `--umbra-button-${stem}-hover-background`,
      componentColor(variant.hover.background, variant.hover.backgroundDarken),
    ),
    declaration(
      indent,
      `--umbra-button-${stem}-hover-foreground`,
      ref(variant.hover.foreground),
    ),
    declaration(
      indent,
      `--umbra-button-${stem}-hover-border-color`,
      borderColor(variant.hover.border, variant.hover.borderDarken),
    ),
    declaration(
      indent,
      `--umbra-button-${stem}-pressed-background`,
      componentColor(variant.pressed.background, variant.pressed.backgroundDarken),
    ),
    declaration(
      indent,
      `--umbra-button-${stem}-pressed-foreground`,
      ref(variant.pressed.foreground),
    ),
    declaration(
      indent,
      `--umbra-button-${stem}-pressed-border-color`,
      borderColor(variant.pressed.border, variant.pressed.borderDarken),
    ),
    declaration(
      indent,
      `--umbra-button-${stem}-disabled-background`,
      variant.disabled.background === null
        ? "transparent"
        : `color-mix(in srgb, ${ref(variant.disabled.background)} ${number(
            variant.disabled.opacity * 100,
          )}%, transparent)`,
    ),
    declaration(
      indent,
      `--umbra-button-${stem}-disabled-opacity`,
      number(variant.disabled.opacity),
    ),
  ];
  return lines;
}

function inputDeclarations(tokenSet: TokenSet, indent: string): string[] {
  const lines = [
    declaration(indent, "--umbra-input-height", sizeRef(tokenSet.components.inputHeight)),
    declaration(indent, "--umbra-input-radius", ref(tokenSet.components.inputRadius)),
  ];
  for (const state of tokenSet.components.inputs) {
    const stem = cssStem(state.name.toLowerCase());
    lines.push(
      declaration(indent, `--umbra-input-${stem}-border-color`, ref(state.border)),
      declaration(indent, `--umbra-input-${stem}-background`, ref(state.background)),
      declaration(indent, `--umbra-input-${stem}-foreground`, ref(state.text)),
    );
  }
  return lines;
}

function componentDeclarations(tokenSet: TokenSet, indent: string): string[] {
  const lines: string[] = [];
  for (const variant of tokenSet.components.buttons) {
    lines.push(...buttonDeclarations(variant, indent));
  }
  lines.push(...inputDeclarations(tokenSet, indent));
  lines.push(
    declaration(indent, "--umbra-focus-width", px(tokenSet.focus.width)),
    declaration(indent, "--umbra-focus-offset", px(tokenSet.focus.offset)),
    declaration(indent, "--umbra-focus-color", ref(tokenSet.focus.color)),
    declaration(
      indent,
      "--umbra-focus-ring",
      `0 0 0 var(--umbra-focus-width) var(--umbra-focus-color)`,
    ),
    declaration(
      indent,
      "--umbra-dark-surface-border-width",
      px(tokenSet.darkSurfaceBorder.width),
    ),
    declaration(
      indent,
      "--umbra-dark-surface-border-color",
      ref(tokenSet.darkSurfaceBorder.color),
    ),
  );
  return lines;
}

function themeBlock(tokenSet: TokenSet): string[] {
  const lines = ["@theme {"];
  for (const color of tokenSet.colors) {
    lines.push(themeColor(color.name));
  }
  for (const role of tokenSet.roles) {
    lines.push(themeColor(role.name));
  }
  for (const font of Object.values(tokenSet.fonts)) {
    lines.push(`--font-${cssStem(font.key)}: ${ref(`font-${font.key}`)};`);
  }
  for (const token of tokenSet.typography) {
    lines.push(
      `--text-${cssStem(token.name)}: ${ref(`type-${token.name}-size`)};`,
      `--text-${cssStem(token.name)}--line-height: ${ref(
        `type-${token.name}-line-height`,
      )};`,
      `--text-${cssStem(token.name)}--font-weight: ${ref(
        `type-${token.name}-weight`,
      )};`,
      `--text-${cssStem(token.name)}--font-family: ${ref(
        `type-${token.name}-family`,
      )};`,
    );
  }
  for (const token of tokenSet.spacing) {
    lines.push(themeSpacing(token.name.replace(/^space-/u, ""), token.name));
  }
  for (const token of tokenSet.sizing) {
    lines.push(themeSpacing(token.name, `size-${token.name}`));
  }
  for (const token of tokenSet.radii) {
    lines.push(`--radius-${cssStem(token.name.replace(/^radius-/u, ""))}: ${ref(token.name)};`);
  }
  for (const token of tokenSet.shadows) {
    lines.push(`--shadow-${token.name.replace(/^shadow-/u, "")}: ${ref(token.name)};`);
  }
  // NFR-030: Tailwind resolves this namespace inside media queries, so the
  // entries must be static lengths; a var() reference compiles to an invalid
  // condition. The mobile device class is the unprefixed base and never a
  // breakpoint entry: a zero-width breakpoint would also collapse the generated
  // container widths.
  for (const breakpoint of tokenSet.breakpoints) {
    if (breakpoint.min === 0) {
      continue;
    }
    lines.push(`--breakpoint-${cssStem(breakpoint.name)}: ${px(breakpoint.min)};`);
  }
  lines.push("}");
  return lines;
}

function rootBlock(tokenSet: TokenSet): string[] {
  const lines = [":root {", "  color-scheme: light;"];
  lines.push(...colorDeclarations(tokenSet, "light", "  "));
  lines.push(...roleDeclarations(tokenSet, "  "));
  for (const font of Object.values(tokenSet.fonts)) {
    lines.push(declaration("  ", `--umbra-font-${cssStem(font.key)}`, font.stack));
  }
  lines.push(...typeDeclarations(tokenSet, "mobile", "  "));
  lines.push(...scaleDeclarations(tokenSet, "mobile", "space", "  "));
  lines.push(...scaleDeclarations(tokenSet, "mobile", "size", "  "));
  for (const token of tokenSet.radii) {
    lines.push(declaration("  ", `--umbra-${cssStem(token.name)}`, px(token.value)));
  }
  lines.push(...shadowDeclarations(tokenSet, "light", "  ", false));
  for (const breakpoint of tokenSet.breakpoints) {
    lines.push(
      declaration("  ", `--umbra-breakpoint-${cssStem(breakpoint.name)}`, px(breakpoint.min)),
    );
  }
  lines.push(...componentDeclarations(tokenSet, "  "));
  lines.push("}");
  return lines;
}

function darkDeclarations(tokenSet: TokenSet, indent: string): string[] {
  return [
    declaration(indent, "color-scheme", "dark"),
    ...colorDeclarations(tokenSet, "dark", indent),
    ...shadowDeclarations(tokenSet, "dark", indent, true),
  ];
}

function darkAttributeBlock(tokenSet: TokenSet): string[] {
  return [
    '[data-theme="dark"] {',
    ...darkDeclarations(tokenSet, "  "),
    "}",
  ];
}

function darkMediaBlock(tokenSet: TokenSet): string[] {
  return [
    "@media (prefers-color-scheme: dark) {",
    "  :root:not([data-theme]) {",
    ...darkDeclarations(tokenSet, "    "),
    "  }",
    "}",
  ];
}

function deviceBlock(tokenSet: TokenSet, device: Device): string[] {
  const breakpoint = tokenSet.breakpoints.find((candidate) => candidate.name === device);
  if (!breakpoint || breakpoint.min === 0) {
    return [];
  }
  const lines = [
    `@media (min-width: ${px(breakpoint.min)}) {`,
    "  :root {",
    ...typeDeclarations(tokenSet, device, "    "),
    ...scaleDeclarations(tokenSet, device, "space", "    "),
    ...scaleDeclarations(tokenSet, device, "size", "    "),
    "  }",
    "}",
  ];
  return lines;
}

/**
 * Emit the Tailwind bridge and its mode/device scoped values. Theme entries
 * reference those scoped variables, so changing the mode attribute re-themes
 * without regenerating or recompiling the stylesheet.
 */
export function renderCss(tokenSet: TokenSet): string {
  const lines = [
    ...themeBlock(tokenSet),
    "",
    ...rootBlock(tokenSet),
    "",
    ...darkAttributeBlock(tokenSet),
    "",
    ...darkMediaBlock(tokenSet),
  ];
  for (const device of DEVICES.slice(1)) {
    const block = deviceBlock(tokenSet, device);
    if (block.length > 0) {
      lines.push("", ...block);
    }
  }
  return `${lines.join("\n")}\n`;
}
