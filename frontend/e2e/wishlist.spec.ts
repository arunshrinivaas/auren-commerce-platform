import { expect, test } from "@playwright/test";

const ARTIFACT_DIR =
  "/Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba";

test.describe("Wishlist & Saved Collections", () => {
  test("Product card, PDP (including Coming Soon), header count, and /wishlist collections CRUD", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });

    // 1. Shop product-card wishlist toggle
    await page.goto("/shop?q=Boxy%20Poplin", {
      waitUntil: "networkidle",
    });
    await expect(page.getByTestId("header-wishlist-count")).toHaveText("(0)");

    const cardBtn = page.getByTestId(
      "wishlist-card-toggle-boxy-poplin-overshirt"
    );
    await expect(cardBtn).toBeVisible();
    await cardBtn.click();
    await expect(page.getByTestId("header-wishlist-count")).toHaveText("(1)");

    // Reload to verify guest cookie persistence
    await page.reload({ waitUntil: "networkidle" });
    await expect(page.getByTestId("header-wishlist-count")).toHaveText("(1)");

    // 2. PDP wishlist toggle on Coming Soon product
    await page.goto("/products/classic-woven-boxer", {
      waitUntil: "networkidle",
    });
    const pdpBtn = page.getByTestId("wishlist-toggle-classic-woven-boxer");
    await expect(pdpBtn).toBeVisible();
    await pdpBtn.click();
    await expect(pdpBtn).toContainText("Saved in Wishlist");
    await expect(page.getByTestId("header-wishlist-count")).toHaveText("(2)");

    // 3. Dedicated /wishlist page & collection CRUD
    await page.goto("/wishlist", { waitUntil: "networkidle" });
    await expect(page.getByTestId("wishlist-guest-banner")).toBeVisible();
    await expect(
      page.getByTestId("wishlist-item-boxy-poplin-overshirt")
    ).toBeVisible();
    await expect(
      page.getByTestId("wishlist-item-classic-woven-boxer")
    ).toBeVisible();
    await expect(
      page.getByTestId("wishlist-item-classic-woven-boxer")
    ).toContainText("By Enquiry");

    // Create collection
    await page.getByTestId("create-collection-input").fill("Autumn Tailoring");
    await page.getByTestId("create-collection-submit").click();
    await expect(
      page.getByTestId("collection-tab-Autumn Tailoring")
    ).toBeVisible();

    // Rename collection
    await page.getByTestId("rename-collection-btn").click();
    await page.getByTestId("rename-collection-input").fill("Winter Tailoring");
    await page.getByRole("button", { name: "Save", exact: true }).click();
    await expect(
      page.getByTestId("collection-tab-Winter Tailoring")
    ).toBeVisible();

    // Delete collection
    await page.getByTestId("delete-collection-btn").click();
    await expect(
      page.getByTestId("collection-tab-Winter Tailoring")
    ).toBeHidden();

    await page.screenshot({
      path: `${ARTIFACT_DIR}/wishlist_page_1440.png`,
      fullPage: false,
    });

    // Remove one item from default Wishlist
    await page.getByTestId("wishlist-remove-classic-woven-boxer").click();
    await expect(
      page.getByTestId("wishlist-item-classic-woven-boxer")
    ).toBeHidden();
    await expect(page.getByTestId("header-wishlist-count")).toHaveText("(1)");
  });

  test("Guest-to-customer merge on registration/login", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });

    // Save item as guest
    await page.goto("/products/boxy-poplin-overshirt", {
      waitUntil: "networkidle",
    });
    await page.getByTestId("wishlist-toggle-boxy-poplin-overshirt").click();
    await expect(page.getByTestId("header-wishlist-count")).toHaveText("(1)");

    // Register a new account via /account
    const uniqueEmail = `wish_e2e_${Date.now()}@example.com`;
    await page.goto("/account", { waitUntil: "networkidle" });
    await page.getByRole("button", { name: /create account|register/i }).click();
    await page.locator('input[type="email"]').fill(uniqueEmail);
    await page.locator('input[type="password"]').fill("Password123!");
    const textInputs = page.locator('input[type="text"]');
    await textInputs.nth(0).fill("Auren");
    await textInputs.nth(1).fill("Tester");
    await page.locator('button[type="submit"]').click();

    await expect(page.getByRole("button", { name: "Sign Out" })).toBeVisible();

    // Verify guest wishlist merged into authenticated account
    await page.goto("/wishlist", { waitUntil: "networkidle" });
    await expect(page.getByTestId("wishlist-guest-banner")).toBeHidden();
    await expect(
      page.getByTestId("wishlist-item-boxy-poplin-overshirt")
    ).toBeVisible();
    await expect(page.getByTestId("header-wishlist-count")).toHaveText("(1)");
  });

  test("Mobile 390x844: /wishlist renders without horizontal overflow", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/wishlist", { waitUntil: "networkidle" });

    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth
    );
    expect(overflow).toBe(false);

    await page.screenshot({
      path: `${ARTIFACT_DIR}/wishlist_mobile_390.png`,
      fullPage: false,
    });
  });
});
