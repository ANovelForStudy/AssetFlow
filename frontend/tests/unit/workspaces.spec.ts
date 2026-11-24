import { describe, expect, it } from "vitest";
import {
  canAssign,
  canEdit,
  canManage,
  type WorkspaceRole,
} from "../../lib/workspaces";

describe("workspace capabilities", () => {
  it.each<[WorkspaceRole, boolean, boolean]>([
    ["owner", true, true],
    ["admin", true, true],
    ["editor", true, false],
    ["viewer", false, false],
  ])("shows the appropriate controls for %s", (role, edit, manage) => {
    expect(canEdit(role)).toBe(edit);
    expect(canManage(role)).toBe(manage);
  });
  it("hides actions without a current membership", () => {
    expect(canEdit()).toBe(false);
    expect(canManage()).toBe(false);
  });
  it.each<WorkspaceRole>(["owner", "admin", "editor", "viewer"])(
    "prevents %s from changing the owner",
    (role) => {
      expect(canAssign(role, "owner")).toBe(false);
    },
  );
  it("reserves administrator management for the owner", () => {
    expect(canAssign("admin", "admin")).toBe(false);
    expect(canAssign("owner", "admin")).toBe(true);
    expect(canAssign("admin", "editor")).toBe(true);
  });
});
