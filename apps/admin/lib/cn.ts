/** Joins conditional class names without pulling in a utility dependency. */
export function cx(...values: ReadonlyArray<string | false | null | undefined>): string {
  return values.filter((value): value is string => Boolean(value)).join(" ");
}
