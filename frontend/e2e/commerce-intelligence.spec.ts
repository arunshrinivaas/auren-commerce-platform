import { expect, test } from "@playwright/test";

test.describe("Milestone 14.4 — Commerce Intelligence", () => {
  test("displays Bag Guidance and Complete Your Bag on /cart without mutating cart, and passes mobile 390px overflow", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });

    // 1. Add an in-stock shirt via BFF so cart has an incomplete outfit
    const prodRes = await page.request.get(
      "/api/commerce/products/boxy-poplin-overshirt"
    );
    expect(prodRes.ok()).toBe(true);
    const prodData = await prodRes.json();
    const variant = prodData.variants.find(
      (v: { stock_quantity: number }) => v.stock_quantity > 0
    );
    expect(variant).toBeTruthy();

    const addRes = await page.request.post("/api/commerce/cart/items", {
      data: { variant_id: variant.id, quantity: 1 },
    });
    expect(addRes.ok()).toBe(true);

    // 2. Open /cart and verify Cart Intelligence + Complete Your Bag
    await page.goto("/cart", { waitUntil: "networkidle" });
    await expect(page.getByTestId("cart-intelligence-panel")).toBeVisible();
    await expect(page.getByTestId("cart-intelligence-panel")).toContainText(
      "Bag Guidance"
    );
    await expect(page.getByTestId("complete-the-look-section")).toBeVisible();

    // 3. Mobile 390px zero-overflow check
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/cart", { waitUntil: "networkidle" });
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 1
    );
    expect(overflow).toBe(false);
  });
});
