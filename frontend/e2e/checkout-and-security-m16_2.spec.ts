import { expect, test } from "@playwright/test";

test.describe("Milestone 16.2 — Security Hardening & Customer Journey", () => {
  test("empty checkout guard, guest checkout without URL token leak, and unauthenticated 404", async ({
    page,
    context,
  }) => {
    // 1. Empty cart checkout guard
    await page.goto("/checkout");
    await expect(page.getByText(/Your shopping bag is empty/i)).toBeVisible();
    await expect(page.getByRole("link", { name: /Return to Shop/i })).toBeVisible();

    // 2. Add in-stock Boxy Poplin Overshirt to bag
    await page.goto("/products/boxy-poplin-overshirt");
    await page
      .locator('button[aria-label^="Select size "]:not([disabled])')
      .first()
      .click();
    await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes("/cart") &&
          res.request().method() === "POST" &&
          res.status() < 400
      ),
      page.getByRole("button", { name: /Add to Bag/i }).click(),
    ]);

    await page.goto("/cart");
    await expect(
      page.getByRole("link", { name: "Boxy Poplin Overshirt", exact: true })
    ).toBeVisible();

    // 3. Checkout with simulated payment disclosure
    await page.goto("/checkout");
    await expect(page.getByText(/Payment Preview Notice/i)).toBeVisible();
    await page.fill("#checkout-email", "m162-guest@example.com");
    await page.getByLabel(/Full Name/i).fill("Aarav Mehta");
    await page.getByLabel(/Address Line 1/i).fill("42 Residency Road");
    await page.getByLabel(/City/i).fill("Bengaluru");
    await page.getByLabel(/State/i).fill("Karnataka");
    await page.getByLabel(/Pin Code/i).fill("560001");
    await page.getByRole("button", { name: /Complete Order/i }).click();

    await page.waitForURL(/\/orders\/AUR-/);
    const orderUrl = page.url();
    expect(orderUrl).not.toContain("token=");
    await expect(page.getByText(/Order Confirmation/i)).toBeVisible();
    await expect(page.getByText(/SIMULATED_PAID/i)).toBeVisible();

    // 4. Clearing cookies must deny unauthenticated access to the order confirmation page
    await context.clearCookies();
    const res = await page.goto(orderUrl);
    expect(res?.status()).toBe(404);
  });

  test("storefront responsive check (1440x900 & 390x844), discovery entry, and assistant drawer", async ({
    page,
  }) => {
    const routes = [
      "/shop",
      "/products/boxy-poplin-overshirt",
      "/cart",
      "/checkout",
      "/account",
      "/wishlist",
      "/compare",
      "/concierge",
    ];

    // Desktop 1440x900
    await page.setViewportSize({ width: 1440, height: 900 });
    for (const r of routes) {
      await page.goto(r);
      await page.waitForLoadState("networkidle");
      const { overflow, brokenCount } = await page.evaluate(() => ({
        overflow: document.documentElement.scrollWidth > window.innerWidth,
        brokenCount: Array.from(document.querySelectorAll("img")).filter(
          (img) => img.complete && img.naturalWidth === 0
        ).length,
      }));
      expect(overflow, `Desktop overflow on ${r}`).toBe(false);
      expect(brokenCount, `Broken images on ${r}`).toBe(0);
    }

    // /shop natural-language discovery opens Unified Assistant drawer
    await page.goto("/shop");
    await page.getByTestId("ask-auren-discovery-trigger").click();
    await expect(page.getByTestId("auren-assistant-drawer")).toBeVisible();
    await page.getByLabel("Close AUREN Assistant").click();

    // Mobile 390x844
    await page.setViewportSize({ width: 390, height: 844 });
    for (const r of routes) {
      await page.goto(r);
      await page.waitForLoadState("networkidle");
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth > window.innerWidth
      );
      expect(overflow, `Mobile overflow on ${r}`).toBe(false);
    }

    // Floating trigger hidden on mobile PDP (uses inline button instead)
    await page.goto("/products/boxy-poplin-overshirt");
    await expect(page.getByTestId("pdp-ask-assistant-btn")).toBeVisible();
    await expect(page.getByTestId("auren-assistant-trigger")).toBeHidden();
  });
});
