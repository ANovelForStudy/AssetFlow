import { describe, expect, it } from "vitest";
import { can, type Principal } from "~/lib/auth";
import { mapAsset } from "~/repositories/assets.http";
describe("permissions", () => {
  it("denies anonymous actions", () => {
    expect(can(null, "assets:upload")).toBe(false);
  });
  it.each(["roles:manage", "users:manage"])(
    "does not infer %s from the role name",
    (permission) => {
      const principal: Principal = {
        id: "1",
        email: "a@example.com",
        username: "admin",
        roles: ["admin"],
        permissions: ["assets:read"],
      };
      expect(can(principal, permission)).toBe(false);
    },
  );
});
describe("asset mapping", () => {
  it("preserves server processing state", () => {
    const value = mapAsset({
      id: "1",
      owner_id: "2",
      original_filename: "report.pdf",
      content_type: "application/pdf",
      size_bytes: 42,
      status: "failed",
      created_at: "2026-01-01",
      preview_object_key: null,
      processing_error: "invalid",
    });
    expect(value).toMatchObject({
      name: "report.pdf",
      type: "document",
      status: "failed",
      size: 42,
    });
  });
});
