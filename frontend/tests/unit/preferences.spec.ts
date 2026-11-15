import { describe, expect, it } from "vitest";
import { defaultPreferences, parsePreferences } from "~/lib/preferences";

describe("personal preferences", () => {
  it.each([null, undefined, false, "broken", { view: "invalid", theme: 42 }])(
    "recovers safe defaults from invalid storage: %j",
    (value) => {
      expect(parsePreferences(value)).toEqual(defaultPreferences);
    },
  );
  it.each(["large", "medium", "small", "table"])(
    "restores the %s view without losing other preferences",
    (view) => {
      const saved = { view, theme: "light", sort: "name" };

      const restored = parsePreferences(saved);

      expect(restored).toEqual(saved);
    },
  );
  it("preserves valid settings when another setting is obsolete", () => {
    expect(parsePreferences({ view: "table", theme: "old" })).toEqual({
      view: "table",
      theme: "system",
      sort: "newest",
    });
  });
});
