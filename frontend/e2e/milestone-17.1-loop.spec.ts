import { expect, test } from "@playwright/test";

test.describe("Milestone 17.1 — Merchandising & Unified Conversation", () => {
  test("Ready-to-Ship filter on /shop and /category/shirts works on desktop & mobile", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/shop");
    await page.getByTestId("shop-ready-to-ship-link").click();
    await page.waitForURL(/ready_to_ship=true/);
    await expect(page.getByTestId("ready-to-ship-filter")).toHaveAttribute(
      "aria-pressed",
      "true"
    );
    await expect(page.getByText(/10 products/i)).toBeVisible();

    // Category filter with Ready-to-Ship on mobile 390x844
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/category/shirts");
    await page.getByTestId("ready-to-ship-filter").click();
    await page.waitForURL(/ready_to_ship=true/);
    await expect(page.getByText(/2 products/i)).toBeVisible();
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth
    );
    expect(overflow).toBe(false);
  });

  test("Concierge conversation shares history with Unified AUREN Assistant drawer", async ({
    page,
  }) => {
    await page.goto("/concierge");
    await page
      .getByPlaceholder(/Ask about garments/i)
      .fill("Breathable cotton shirts");
    await page.getByRole("button", { name: /^Ask$/i }).click();
    await expect(page.getByText("Breathable cotton shirts").first()).toBeVisible();

    await page.getByTestId("ask-auren-discovery-trigger").click();
    const drawer = page.getByTestId("auren-assistant-drawer");
    await expect(drawer).toBeVisible();
    await expect(drawer.getByText("Breathable cotton shirts")).toBeVisible();
  });
});
