import { expect, test } from "@playwright/test";

test.describe("Milestone 13.3 — AI Outfit Visualizer", () => {
  test("selects stylist outfit, generates fallback composition, saves to history, deletes, and checks mobile 390px", async ({
    page,
  }) => {
    const uniqueEmail = `viz-e2e-${Date.now()}@example.com`;
    await page.setViewportSize({ width: 1440, height: 900 });

    // 1. Register customer
    await page.goto("/account", { waitUntil: "networkidle" });
    await page.getByRole("button", { name: "Create Account" }).click();
    await page.getByLabel("First Name").fill("Studio");
    await page.getByLabel("Last Name").fill("Client");
    await page.getByLabel("Email").fill(uniqueEmail);
    await page.getByLabel("Password").fill("StrongPassword123!");
    await page.getByRole("button", { name: "Create Account" }).last().click();
    await expect(page.getByText(uniqueEmail)).toBeVisible();

    // 2. Generate a Personal Stylist outfit first
    await page.goto("/intelligence/stylist", { waitUntil: "networkidle" });
    await page.getByTestId("stylist-prompt-input").fill("Suggest an outfit for a dinner date.");
    await page.getByTestId("stylist-submit-button").click();
    await expect(page.getByTestId("stylist-results")).toBeVisible();

    // 3. Open /intelligence/visualizer
    await page.goto("/intelligence/visualizer", { waitUntil: "networkidle" });
    await page.getByRole("button", { name: "Stylist Outfits" }).click();
    await page.locator('[data-testid^="viz-select-stylist-"]').first().click();

    // 4. Generate visualisation (graceful fallback composition when external image key/quota unavailable)
    await page.getByTestId("viz-generate-button").click();
    await expect(page.getByTestId("viz-preview-panel")).toBeVisible();
    await expect(page.getByTestId("viz-disclosure")).toBeVisible();

    // 5. Save visualisation and verify in history, then delete
    await page.getByTestId("viz-save-button").click();
    await expect(page.getByTestId("viz-history-list")).toContainText("Saved");
    await page.locator('[data-testid^="viz-delete-"]').first().click();
    await expect(page.getByText("Visualisation removed.")).toBeVisible();

    // 6. Verify mobile 390px layout has zero horizontal overflow
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/intelligence/visualizer", { waitUntil: "networkidle" });
    await expect(page.getByRole("heading", { name: "AI Outfit Visualizer" })).toBeVisible();
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 1
    );
    expect(overflow).toBe(false);
  });
});
