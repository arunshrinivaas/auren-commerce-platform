import { expect, test } from "@playwright/test";

const ARTIFACT_DIR =
  "/Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba";

const EXPECTED_DEPARTMENTS = [
  { slug: "clothing", name: "Clothing", count: 35, sampleSubcat: "shirts" },
  { slug: "footwear", name: "Footwear", count: 10, sampleSubcat: "sneakers" },
  { slug: "accessories", name: "Accessories", count: 30, sampleSubcat: "jewellery" },
  { slug: "form", name: "Form", count: 5, sampleSubcat: "underwear" },
  { slug: "rituals", name: "Rituals", count: 20, sampleSubcat: "skincare" },
];

test.describe("Shop two-level department navigation", () => {
  test("Level 1 renders 5 department cards with accurate counts and no simultaneous subcategories", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/shop", { waitUntil: "networkidle" });

    const grid = page.getByTestId("shop-departments-grid");
    await expect(grid).toBeVisible();

    for (const dept of EXPECTED_DEPARTMENTS) {
      const card = page.getByTestId(`department-card-${dept.slug}`);
      await expect(card).toBeVisible();
      await expect(card).toContainText(dept.name);
      await expect(card).toContainText(`${dept.count} items`);
    }

    // Subcategory tabs must not be rendered at Level 1
    await expect(page.getByTestId("department-subcategories")).toHaveCount(0);
    await expect(page.getByTestId("view-all-catalogue-link")).toBeVisible();

    await page.screenshot({
      path: `${ARTIFACT_DIR}/shop_departments_1440.png`,
      fullPage: false,
    });
  });

  test("Level 2 renders department subcategories, breadcrumbs, View All, and Form services", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });

    for (const dept of EXPECTED_DEPARTMENTS) {
      await page.goto(`/shop?department=${dept.slug}`, { waitUntil: "networkidle" });

      const breadcrumbs = page.getByTestId("shop-breadcrumbs");
      await expect(breadcrumbs).toBeVisible();
      await expect(breadcrumbs).toContainText("Shop");
      await expect(breadcrumbs).toContainText(dept.name);

      const subcats = page.getByTestId("department-subcategories");
      await expect(subcats).toBeVisible();
      await expect(page.getByTestId("subcategory-view-all")).toBeVisible();
      await expect(page.getByTestId(`subcategory-tab-${dept.sampleSubcat}`)).toBeVisible();

      if (dept.slug === "form") {
        const callout = page.getByTestId("form-services-callout");
        await expect(callout).toBeVisible();
        await expect(callout.locator('a[href="/form"]')).toBeVisible();
        await expect(callout.locator('a[href="/bespoke"]')).toBeVisible();
      } else {
        await expect(page.getByTestId("form-services-callout")).toHaveCount(0);
      }
    }

    // Test interactive flow: Shop -> Clothing -> Shirts (5 products)
    await page.goto("/shop", { waitUntil: "networkidle" });
    await page.getByTestId("department-card-clothing").click();
    await page.waitForURL("**/shop?department=clothing");
    await expect(page.getByTestId("shop-breadcrumbs")).toContainText("Clothing");

    await page.screenshot({
      path: `${ARTIFACT_DIR}/shop_clothing_1440.png`,
      fullPage: false,
    });

    await page.getByTestId("subcategory-tab-shirts").click();
    await page.waitForURL("**/shop?department=clothing&category=shirts");
    await expect(page.getByTestId("shop-breadcrumbs")).toContainText("Shirts");
    await expect(page.locator(".auren-product-grid > div")).toHaveCount(5);
  });

  test("Mobile 390px layout has zero horizontal overflow", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/shop", { waitUntil: "networkidle" });

    await expect(page.getByTestId("shop-departments-grid")).toBeVisible();
    const hasOverflowL1 = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 1
    );
    expect(hasOverflowL1).toBe(false);

    await page.screenshot({
      path: `${ARTIFACT_DIR}/shop_departments_390.png`,
      fullPage: false,
    });

    await page.goto("/shop?department=clothing", { waitUntil: "networkidle" });
    await expect(page.getByTestId("department-subcategories")).toBeVisible();
    const hasOverflowL2 = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 1
    );
    expect(hasOverflowL2).toBe(false);
  });
});
