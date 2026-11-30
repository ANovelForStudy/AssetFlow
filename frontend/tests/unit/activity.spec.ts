import { describe, expect, it } from "vitest";
import { activityPath, canReadActivity } from "~/lib/activity";
import type { WorkspaceRole } from "~/lib/workspaces";

describe("Workspace Activity", () => {
  it.each<[WorkspaceRole | undefined, boolean]>([
    ["owner", true],
    ["admin", true],
    ["editor", false],
    ["viewer", false],
    [undefined, false],
  ])("exposes the activity tab to %s only when permitted", (role, allowed) => {
    const visible = canReadActivity(role);

    expect(visible).toBe(allowed);
  });

  it("requests events for the selected workspace, actor and cursor", () => {
    const filters = {
      actor: "member",
      action: "asset.restored",
      cursor: "entry",
    };

    const path = activityPath("design", filters);

    expect(path).toBe(
      "/api/assets/workspaces/design/activity?limit=25&actor_id=member&action=asset.restored&before=entry",
    );
  });

  it("opens the unfiltered first page without stale parameters", () => {
    const filters = { actor: "", action: "" };

    const path = activityPath("design", filters);

    expect(path).toBe("/api/assets/workspaces/design/activity?limit=25");
  });
});
