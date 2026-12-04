import type { TokenSet } from "../tokens/types.ts";
import { resolveColorToken } from "../tokens/resolve.ts";

function roleValues(tokenSet: TokenSet) {
  return tokenSet.roles.map((role) => {
    const primitive = resolveColorToken(tokenSet.colors, tokenSet.roles, role.name);
    return {
      name: role.name,
      token: role.token,
      light: primitive.light,
      dark: primitive.dark,
    };
  });
}

function darkElevatedShadow(tokenSet: TokenSet, darkShadow: string): string {
  const border = tokenSet.colors.find(
    (color) => color.name === tokenSet.darkSurfaceBorder.color,
  );
  if (!border) {
    throw new Error(
      `Dark-surface border references missing colour ${tokenSet.darkSurfaceBorder.color}.`,
    );
  }
  return `${darkShadow}, 0 0 0 ${tokenSet.darkSurfaceBorder.width}px ${border.dark}`;
}

/**
 * The canonical machine-readable export. It is the only input to the token
 * audit and to the drift check, so it carries resolved values rather than
 * references a second resolver could reinterpret.
 */
export function renderTokensJson(tokenSet: TokenSet): string {
  const payload = {
    deviceClasses: tokenSet.breakpoints.map((breakpoint) => breakpoint.name),
    breakpoints: Object.fromEntries(
      tokenSet.breakpoints.map((breakpoint) => [
        breakpoint.name,
        { min: breakpoint.min, max: breakpoint.max },
      ]),
    ),
    colors: {
      primitives: tokenSet.colors.map((color) => ({
        name: color.name,
        family: color.family,
        shade: color.shade,
        light: color.light,
        dark: color.dark,
        role: color.role,
      })),
      roles: roleValues(tokenSet),
    },
    fonts: Object.fromEntries(
      Object.values(tokenSet.fonts).map((font) => [
        font.key,
        {
          family: font.family,
          fallback: [...font.fallback],
          stack: font.stack,
        },
      ]),
    ),
    typography: tokenSet.typography.map((token) => ({
      name: token.name,
      font: token.font,
      values: token.values,
      usage: token.usage,
    })),
    spacing: tokenSet.spacing.map((token) => ({
      name: token.name,
      values: token.values,
      usage: token.usage,
    })),
    sizing: tokenSet.sizing.map((token) => ({
      name: token.name,
      values: token.values,
      usage: token.usage,
    })),
    radii: tokenSet.radii.map((token) => ({
      name: token.name,
      value: token.value,
      usage: token.usage,
    })),
    shadows: tokenSet.shadows.map((token) => ({
      name: token.name,
      light: token.light,
      dark: token.dark,
      darkElevated: darkElevatedShadow(tokenSet, token.dark),
      usage: token.usage,
    })),
    darkSurfaceBorder: tokenSet.darkSurfaceBorder,
    focus: tokenSet.focus,
    contrastTargets: tokenSet.contrastTargets,
    components: {
      buttons: tokenSet.components.buttons,
      inputs: tokenSet.components.inputs,
      inputHeight: tokenSet.components.inputHeight,
      inputRadius: tokenSet.components.inputRadius,
      disabledOpacity: tokenSet.components.disabledOpacity,
    },
    contrast: tokenSet.contrast,
  };

  return `${JSON.stringify(payload, null, 2)}\n`;
}
