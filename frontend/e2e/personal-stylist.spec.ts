import { expect, test } from "@playwright/test";

test.describe("Milestone 13.2 — Personal Stylist Agent", () => {
  test("retrieves wardrobe, generates 3 dinner-date outfits, saves outfit, requests alternatives, and checks mobile 390px", async ({
    page,
  }) => {
    const uniqueEmail = `stylist-e2e-${Date.now()}@example.com`;
    await page.setViewportSize({ width: 1440, height: 900 });

    // 1. Register customer
    await page.goto("/account", { waitUntil: "networkidle" });
    await page.getByRole("button", { name: "Create Account" }).click();
    await page.getByLabel("First Name").fill("Stylist");
    await page.getByLabel("Last Name").fill("Client");
    await page.getByLabel("Email").fill(uniqueEmail);
    await page.getByLabel("Password").fill("StrongPassword123!");
    await page.getByRole("button", { name: "Create Account" }).last().click();
    await expect(page.getByText(uniqueEmail)).toBeVisible();

    // 2. Add a shirt manually to Digital Wardrobe
    await page.goto("/intelligence/wardrobe", { waitUntil: "networkidle" });
    await page.getByTestId("add-garment-button").click();
    await page.getByRole("button", { name: "Manual Entry" }).click();
    const modal = page.getByTestId("wardrobe-onboarding-modal");
    await modal.getByPlaceholder("e.g. Overshirt").fill("Poplin Overshirt");
    await modal.getByPlaceholder("e.g. Charcoal Wool Overshirt").fill("Warm White Poplin Overshirt");
    await modal.getByPlaceholder("e.g. Charcoal, Warm White").fill("Warm White");
    await modal.getByRole("button", { name: "Save to Wardrobe" }).click();
    await expect(page.getByTestId("wardrobe-zone-rail")).toBeVisible();

    // 3. Open /intelligence/stylist and ask for dinner date outfit
    await page.goto("/intelligence/stylist", { waitUntil: "networkidle" });
    await page.getByTestId("stylist-prompt-input").fill("Suggest an outfit for a dinner date.");
    await page.getByTestId("stylist-submit-button").click();

    const results = page.getByTestId("stylist-results");
    await expect(results).toBeVisible();
    await expect(results.locator("article")).toHaveCount(3);
    await expect(results.locator("article").first()).toContainText("Warm White Poplin Overshirt");
    await expect(results.locator("article").first()).toContainText("Owned");

    // 4. Save first outfit
    await results.getByTestId("save-stylist-outfit-button").first().click();
    await expect(page.getByText(/Saved .* to My Wardrobe/i)).toBeVisible();

    // 5. Request alternatives
    await results.getByTestId("alternatives-stylist-button").first().click();
    await expect(results.locator("article")).toHaveCount(3);

    // 6. Verify mobile 390px layout has zero horizontal overflow
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/intelligence/stylist", { waitUntil: "networkidle" });
    await expect(page.getByTestId("stylist-results")).toBeVisible();
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 1
    );
    expect(overflow).toBe(false);
  });
});
