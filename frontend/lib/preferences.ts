export type AssetView = "large" | "medium" | "small" | "table";

export interface Preferences {
  view: AssetView;
  theme: "light" | "dark" | "system";
  sort: "newest" | "name" | "size";
}

export const defaultPreferences: Preferences = {
  view: "medium",
  theme: "system",
  sort: "newest",
};

export function parsePreferences(value: unknown): Preferences {
  const input =
    value && typeof value === "object" ? (value as Partial<Preferences>) : {};
  return {
    view: ["large", "medium", "small", "table"].includes(input.view ?? "")
      ? input.view!
      : "medium",
    theme: ["light", "dark", "system"].includes(input.theme ?? "")
      ? input.theme!
      : "system",
    sort: ["newest", "name", "size"].includes(input.sort ?? "")
      ? input.sort!
      : "newest",
  };
}
