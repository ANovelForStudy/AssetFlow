export function cn(...values: Array<string | boolean | undefined>) {
  return values.filter(Boolean).join(" ");
}
