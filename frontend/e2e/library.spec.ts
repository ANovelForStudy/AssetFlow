import { randomUUID } from "node:crypto";
import { expect, test } from "@playwright/test";

test("a new member can upload an asset and see it become ready", async ({
  page,
}) => {
  const suffix = randomUUID().slice(0, 8);
  const filename = `browser-${suffix}.txt`;
  await page.goto("/login");

  await page.getByRole("button", { name: /Create an account/ }).click();
  await page.getByLabel("Username").fill(`browser_${suffix}`);
  await page.getByLabel("Email address").fill(`browser-${suffix}@example.com`);
  await page.getByLabel("Password").fill(`Test-only-${randomUUID()}`);
  await page.getByRole("button", { name: "Create workspace account" }).click();
  await expect(
    page.getByRole("heading", { name: /Asset library/ }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Upload files" }).click();
  const dialog = page
    .locator("section")
    .filter({ has: page.getByRole("heading", { name: "Upload assets" }) });
  await dialog.locator('input[type="file"]').setInputFiles({
    name: filename,
    mimeType: "text/plain",
    buffer: Buffer.from("AssetFlow browser test"),
  });
  await dialog.getByRole("button", { name: "Add to library" }).click();

  await expect(
    page.getByRole("link", { name: new RegExp(filename) }),
  ).toContainText(/ready/i);
});
