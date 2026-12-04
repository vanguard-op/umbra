import { TokenParseError } from "../tokens/types.ts";

/** One mechanical name mapping shared by the CSS and Dart emitters. */
export function dartName(tokenName: string): string {
  const parts = tokenName.split(/[^a-zA-Z0-9]+/u).filter(Boolean);
  const camel = parts
    .map((part, index) => {
      const lower = part.toLowerCase();
      if (index === 0) {
        return lower;
      }
      return lower.charAt(0).toUpperCase() + lower.slice(1);
    })
    .join("");
  if (!/^[a-z][a-zA-Z0-9]*$/u.test(camel)) {
    throw new TokenParseError(
      `Token "${tokenName}" cannot be mapped mechanically to a Dart identifier.`,
    );
  }
  return camel;
}

/** The canonical custom-property stem for a specification token name. */
export function cssStem(tokenName: string): string {
  if (!/^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$/u.test(tokenName)) {
    throw new TokenParseError(
      `Token "${tokenName}" cannot be mapped mechanically to a CSS custom property.`,
    );
  }
  return tokenName;
}

export function cssVar(tokenName: string): string {
  return `--umbra-${cssStem(tokenName)}`;
}

export function cssRoleVar(tokenName: string): string {
  return `--umbra-${cssStem(tokenName)}`;
}
