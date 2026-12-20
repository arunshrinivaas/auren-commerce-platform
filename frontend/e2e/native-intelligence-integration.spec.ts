import { expect, test } from "@playwright/test";

test.describe("Milestone 14.1 — Native Storefront Intelligence Integration", () => {
  test("integrates Fit, Complete the Look, Visualizer, Wardrobe, Care, and clean navigation end-to-end", async ({
    page,
  }) => {
    const uniqueEmail = `m14-e2e-${Date.now()}@example.com`;
    await page.setViewportSize({ width: 1440, height: 900 });

    // 1. Register customer on /account
    await page.goto("/account", { waitUntil: "networkidle" });
    await page.getByRole("button", { name: "Create Account" }).click();
    await page.getByLabel("First Name").fill("Native");
    await page.getByLabel("Last Name").fill("Shopper");
    await page.getByLabel("Email").fill(uniqueEmail);
    await page.getByLabel("Password").fill("StrongPassword123!");
    await page.getByRole("button", { name: "Create Account" }).last().click();
    await expect(page.getByText(uniqueEmail)).toBeVisible();

    // Verify Account links to /account/wardrobe and /account/orders
    await expect(page.getByTestId("account-my-wardrobe-link")).toBeVisible();
    await expect(page.getByTestId("account-orders-care-link")).toBeVisible();

    // 2. Verify Footer has zero standalone /intelligence/* links
    const footerIntelligenceLinks = await page
      .locator('footer a[href^="/intelligence/"]')
      .count();
    expect(footerIntelligenceLinks).toBe(0);

    // 3. Place an order for Fine Merino Crewneck so /account/orders has a purchase
    const prodRes = await page.request.get(
      "/api/commerce/products/fine-merino-crewneck"
    );
    expect(prodRes.ok()).toBe(true);
    const prodData = await prodRes.json();
    const variant = prodData.variants.find(
      (v: { stock_quantity: number }) => v.stock_quantity > 0
    );
    expect(variant).toBeTruthy();

    await page.request.post("/api/commerce/cart/items", {
      data: { variant_id: variant.id, quantity: 1 },
    });
    const checkoutRes = await page.request.post("/api/commerce/checkout", {
      data: {
        email: uniqueEmail,
        shipping_method: "Standard",
        shipping_address: {
          recipient_name: "Native Shopper",
          line1: "42 Marine Drive",
          city: "Mumbai",
          state: "Maharashtra",
          postal_code: "400001",
          country: "IN",
          phone: "+919876543210",
        },
      },
    });
    expect(checkoutRes.ok()).toBe(true);

    // 4. PDP: Find my size + Complete the Look + Visualise this Look
    await page.goto("/products/fine-merino-crewneck", {
      waitUntil: "networkidle",
    });
    await page.getByTestId("pdp-find-my-size").click();
    await expect(page.getByTestId("pdp-fit-result")).toBeVisible();

    await expect(page.getByTestId("complete-the-look-section")).toBeVisible();
    await page.getByTestId("visualise-this-look-button").click();
    await expect(page.getByTestId("pdp-visualizer-preview")).toBeVisible();

    // 5. Shop: Stylist recommendation section
    await page.goto("/shop?department=clothing", { waitUntil: "networkidle" });
    await expect(
      page.getByTestId("stylist-recommendation-section")
    ).toBeVisible();

    // 6. Account -> My Wardrobe (/account/wardrobe) + Style my Wardrobe
    await page.goto("/account/wardrobe", { waitUntil: "networkidle" });
    await expect(page.getByTestId("wardrobe-stylist-bar")).toBeVisible();
    await page.getByTestId("style-my-wardrobe-btn").click();
    await expect(page.getByTestId("wardrobe-stylist-outfits")).toBeVisible();

    // 7. Account -> Orders & Garment Care (/account/orders)
    await page.goto("/account/orders", { waitUntil: "networkidle" });
    await expect(page.getByTestId("care-purchases-list")).toContainText(
      "Fine Merino Crewneck"
    );
    await expect(page.getByTestId("care-verification-badge")).toContainText(
      "BRAND_VERIFIED"
    );

    // 8. Mobile 390px zero-overflow check on integrated routes
    await page.setViewportSize({ width: 390, height: 844 });
    for (const route of [
      "/products/fine-merino-crewneck",
      "/account/wardrobe",
      "/account/orders",
    ]) {
      await page.goto(route, { waitUntil: "networkidle" });
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth > window.innerWidth + 1
      );
      expect(overflow).toBe(false);
    }
  });
});
