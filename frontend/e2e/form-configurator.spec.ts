import { expect, test } from "@playwright/test";

test.describe("Milestone 8B — Customised Essentials & Empty State Verification", () => {
  test("verifies honest empty state on /form when live catalogue has no Form products", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/form");

    await expect(
      page.getByRole("heading", { name: "Available Form Pieces" })
    ).toBeVisible();

    // Honest empty state when live DB has 0 Form products (no fabricated data)
    await expect(
      page.getByText(/AUREN Form seasonal silhouettes are currently in curation review/i)
    ).toBeVisible();

    await page.screenshot({
      path: "test-results/m8b-form-empty-desktop.png",
      fullPage: true,
    });

    // Mobile responsiveness check (390x844)
    await page.setViewportSize({ width: 390, height: 844 });
    const mobileOverflow = await page.evaluate(
      () =>
        document.documentElement.scrollWidth >
        document.documentElement.clientWidth
    );
    expect(mobileOverflow).toBe(false);

    await page.screenshot({
      path: "test-results/m8b-form-empty-mobile.png",
      fullPage: true,
    });
  });

  test("returns 404 cleanly for non-existent Form product slug", async ({ page }) => {
    const response = await page.goto("/form/non-existent-custom-garment");
    expect(response?.status()).toBe(404);
  });
});
