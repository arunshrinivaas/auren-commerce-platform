import { expect, test } from "@playwright/test";

test.describe("Milestone 13.1 — Digital Wardrobe Walk-In Closet", () => {
  test("register customer, upload garment with consent, confirm classification, create outfit, and verify mobile 390px", async ({
    page,
  }) => {
    const uniqueEmail = `wardrobe-${Date.now()}@example.com`;
    await page.setViewportSize({ width: 1440, height: 900 });

    // 1. Register customer
    await page.goto("/account", { waitUntil: "networkidle" });
    await page.getByRole("button", { name: "Create Account" }).click();
    await page.getByLabel("First Name").fill("Closet");
    await page.getByLabel("Last Name").fill("Member");
    await page.getByLabel("Email").fill(uniqueEmail);
    await page.getByLabel("Password").fill("StrongPassword123!");
    await page.getByRole("button", { name: "Create Account" }).last().click();
    await expect(page.getByText(uniqueEmail)).toBeVisible();

    const consoleErrors: string[] = [];
    const failedResponses: string[] = [];
    page.on("pageerror", (err) => consoleErrors.push(err.message));
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });
    page.on("response", (res) => {
      if (res.status() >= 400 && res.url().includes("/api/")) {
        failedResponses.push(`${res.status()} ${res.url()}`);
      }
    });

    // 2. Navigate to /intelligence/wardrobe
    await page.goto("/intelligence/wardrobe", { waitUntil: "networkidle" });
    await expect(page.getByRole("heading", { name: "My Wardrobe" })).toBeVisible();
    await expect(page.getByTestId("wardrobe-empty-state")).toBeVisible();

    // 3. Generate a 140x160 PNG in browser and upload via file input
    const pngDataUrl = await page.evaluate(() => {
      const c = document.createElement("canvas");
      c.width = 140;
      c.height = 160;
      const ctx = c.getContext("2d")!;
      ctx.fillStyle = "#252522";
      ctx.fillRect(0, 0, 140, 160);
      return c.toDataURL("image/png");
    });
    const base64Data = pngDataUrl.split(",")[1];
    const pngBuffer = Buffer.from(base64Data, "base64");

    await page.getByTestId("add-garment-button").click();
    await expect(page.getByTestId("wardrobe-onboarding-modal")).toBeVisible();
    await page.getByTestId("wardrobe-consent-checkbox").check();
    await page.getByTestId("wardrobe-file-input").setInputFiles({
      name: "charcoal-overshirt.png",
      mimeType: "image/png",
      buffer: pngBuffer,
    });

    // 4. Confirm AI classification
    await expect(page.getByTestId("wardrobe-confirm-modal")).toBeVisible();
    await page.getByTestId("confirm-classification-submit").click();

    // 5. Verify Hanging Rails zone and Detail Drawer
    await expect(page.getByTestId("wardrobe-zone-rail")).toBeVisible();
    await expect(page.getByTestId("wardrobe-detail-drawer")).toBeVisible();

    // Close drawer, create outfit
    await page.getByLabel("Close detail drawer").click();
    await page.getByTestId("create-outfit-button").click();
    const outfitModal = page.getByTestId("create-outfit-modal");
    await expect(outfitModal).toBeVisible();
    await outfitModal.locator('input[type="text"]').first().fill("Evening Gallery");
    await outfitModal.locator('input[type="checkbox"]').first().check();
    await outfitModal.getByRole("button", { name: "Save Outfit" }).click();
    await expect(page.getByTestId("wardrobe-outfits-list")).toContainText("Evening Gallery");

    // 6. Verify mobile 390px layout has zero horizontal overflow and no broken images
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/intelligence/wardrobe", { waitUntil: "networkidle" });
    await expect(page.getByTestId("wardrobe-zone-rail")).toBeVisible();
    const brokenImages = await page.evaluate(() =>
      Array.from(document.querySelectorAll("img")).filter(
        (img) => !img.complete || img.naturalWidth === 0
      ).length
    );
    expect(brokenImages).toBe(0);
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 1
    );
    expect(overflow).toBe(false);
    expect(consoleErrors).toEqual([]);
    expect(failedResponses).toEqual([]);
  });
});
