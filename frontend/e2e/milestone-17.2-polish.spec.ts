import { expect, test } from "@playwright/test";

test.describe("Milestone 17.2 Phase 1 — Search, Availability & Direct Purchase", () => {
  test("17.2A Header live search autocomplete, keyboard Escape, and no-results state", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/");
    await page.getByLabel("Toggle product search").click();

    const input = page.getByTestId("header-search-input");
    // Short 1-char query must not open dropdown
    await input.fill("b");
    await expect(page.getByTestId("header-search-dropdown")).toBeHidden();

    // Valid query shows live suggestions
    await input.fill("Boxy");
    const dropdown = page.getByTestId("header-search-dropdown");
    await expect(dropdown).toBeVisible();
    const suggestion = page.getByTestId("search-suggestion-boxy-poplin-overshirt");
    await expect(suggestion).toBeVisible();
    await expect(suggestion).toContainText("Ready to Ship");

    // No-results state
    await input.fill("zzznomatch");
    await expect(dropdown.getByText(/No matching pieces found/i)).toBeVisible();

    // Escape closes search
    await input.press("Escape");
    await expect(input).toBeHidden();
  });

  test("17.2B ProductCard Ready-to-Ship vs By Enquiry availability clarity", async ({
    page,
  }) => {
    await page.goto("/shop?ready_to_ship=true");
    await expect(page.getByTestId("ready-to-ship-badge").first()).toBeVisible();
    await expect(page.getByTestId("unavailable-badge")).toHaveCount(0);

    await page.goto("/category/shirts");
    await expect(page.getByTestId("ready-to-ship-badge").first()).toBeVisible();
    await expect(page.getByTestId("unavailable-badge").first()).toBeVisible();
  });

  test("17.2C Direct Add to Bag from Wishlist and Compare on desktop & mobile", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/products/boxy-poplin-overshirt");
    await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes("/wishlist") &&
          res.request().method() === "POST" &&
          res.status() < 400
      ),
      page.getByTestId("wishlist-toggle-boxy-poplin-overshirt").click(),
    ]);
    const compareBtn = page.getByTestId("compare-toggle-boxy-poplin-overshirt");
    await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes("/comparison") &&
          res.request().method() === "POST" &&
          res.status() < 400
      ),
      compareBtn.click(),
    ]);
    await expect(compareBtn).toHaveAttribute("aria-pressed", "true");

    // Wishlist direct Add to Bag
    await page.goto("/wishlist");
    const wSelect = page.getByTestId("quick-add-select-boxy-poplin-overshirt");
    const wBtn = page.getByTestId("quick-add-btn-boxy-poplin-overshirt");
    await expect(wBtn).toBeDisabled();
    const firstValidValue = await wSelect
      .locator("option:not([disabled])")
      .nth(1)
      .getAttribute("value");
    expect(firstValidValue).toBeTruthy();
    await wSelect.selectOption(firstValidValue!);
    await expect(wBtn).toBeEnabled();
    await wBtn.click();
    await expect(
      page.getByTestId("quick-add-success-boxy-poplin-overshirt")
    ).toHaveText("Added to Bag");

    // Compare direct Add to Bag on mobile 390x844
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/compare");
    const cSelect = page.getByTestId("quick-add-select-boxy-poplin-overshirt");
    const cBtn = page.getByTestId("quick-add-btn-boxy-poplin-overshirt");
    await expect(cSelect).toBeEnabled();
    const cValidValue = await cSelect
      .locator("option:not([disabled])")
      .nth(1)
      .getAttribute("value");
    await cSelect.selectOption(cValidValue!);
    await cBtn.click();
    await expect(
      page.getByTestId("quick-add-success-boxy-poplin-overshirt")
    ).toHaveText("Added to Bag");

    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth
    );
    expect(overflow).toBe(false);
  });
});
