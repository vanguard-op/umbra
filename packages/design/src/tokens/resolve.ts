import type { ColorRole, ColorToken } from "./types.ts";
import { TokenParseError } from "./types.ts";

/**
 * Resolve a primitive or a structural role to the colour token carrying its
 * value. Roles may point at another role; the walk is cycle-checked.
 */
export function resolveColorToken(
  colors: readonly ColorToken[],
  roles: readonly ColorRole[],
  name: string,
): ColorToken {
  const visited = new Set<string>();
  let current = name;
  for (;;) {
    const primitive = colors.find((color) => color.name === current);
    if (primitive) {
      return primitive;
    }
    const role = roles.find((candidate) => candidate.name === current);
    if (!role) {
      throw new TokenParseError(`Unknown colour token or role "${current}".`);
    }
    if (visited.has(current)) {
      throw new TokenParseError(`Colour role "${name}" contains a reference cycle.`);
    }
    visited.add(current);
    current = role.token;
  }
}
