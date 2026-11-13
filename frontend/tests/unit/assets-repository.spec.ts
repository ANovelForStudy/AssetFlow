import { describe, expect, it } from "vitest";
import { mockAssetsRepository } from "~/repositories/assets.repository";

describe("mockAssetsRepository", () => {
  it("filters the catalogue by a case-insensitive filename", async () => {
    await expect(mockAssetsRepository.list("BRAND")).resolves.toHaveLength(1);
  });
  it("returns a processing asset when a file is uploaded", async () => {
    const [asset] = await mockAssetsRepository.upload([new File(["x"], "new.png", { type: "image/png" })]);
    expect(asset).toMatchObject({ name: "new.png", status: "processing", type: "image" });
  });
});
