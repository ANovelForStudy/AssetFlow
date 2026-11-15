import { describe, expect, it } from "vitest";
import { uploadSchema } from "~/lib/asset-schema";

describe("uploadSchema", () => {
  it("rejects an upload with no selected files", () => {
    expect(uploadSchema.safeParse({ files: [] }).success).toBe(false);
  });
  it("accepts one supported file before the API request is made", () => {
    const file = new File(["content"], "brief.pdf", {
      type: "application/pdf",
    });
    expect(uploadSchema.safeParse({ files: [file] }).success).toBe(true);
  });
  it.each([
    "application/javascript",
    "image/svg+xml",
    "application/octet-stream",
  ])("rejects unsupported type %s", (type) => {
    const file = new File(["content"], "upload", { type });

    expect(uploadSchema.safeParse({ files: [file] }).success).toBe(false);
  });
  it("rejects an empty file", () => {
    const file = new File([], "empty.txt", { type: "text/plain" });

    expect(uploadSchema.safeParse({ files: [file] }).success).toBe(false);
  });
});
