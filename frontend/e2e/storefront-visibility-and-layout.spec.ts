import { expect, test } from "@playwright/test";

const DEPARTMENTS = [
  { slug: "clothing", expectedTotal: 35, expectedFirstPageCards: 24 },
  { slug: "accessories", expectedTotal: 30, expectedFirstPageCards: 24 },
  { slug: "rituals", expectedTotal: 20, expectedFirstPageCards: 20 },
  { slug: "footwear", expectedTotal: 10, expectedFirstPageCards: 10 },
  { slug: "form", expectedTotal: 5, expectedFirstPageCards: 5 },
];

test.describe("Storefront Catalogue Visibility & Layout", () => {
  test("All 5 departments display expected counts and products on /shop", async ({
    page,
  }) => {
    await page.goto("/shop");
    await expect(page.getByTestId("shop-departments-grid")).toBeVisible();

    for (const dept of DEPARTMENTS) {
      await expect(page.getByTestId(`department-card-${dept.slug}`)).toContainText(
        `${dept.expectedTotal} items`
      );
    }

    for (const dept of DEPARTMENTS) {
      await page.goto(`/shop?department=${dept.slug}`);
      await expect(page.getByTestId("subcategory-view-all")).toContainText(
        `View All (${dept.expectedTotal})`
      );
      await expect(page.locator(".auren-product-grid > div")).toHaveCount(
        dept.expectedFirstPageCards
      );
    }
  });

  test("/category/<department> routes resolve to their department listings", async ({
    page,
  }) => {
    for (const dept of [
      { slug: "footwear", minCards: 10 },
      { slug: "accessories", minCards: 24 },
      { slug: "rituals", minCards: 20 },
    ]) {
      await page.goto(`/category/${dept.slug}`);
      await expect(page).toHaveURL(new RegExp(`/shop\\?department=${dept.slug}`));
      await expect(page.locator(".auren-product-grid > div")).toHaveCount(
        dept.minCards
      );
    }
  });

  test("Ready to Ship is explicit (10 products) and PDP navigation works from Footwear", async ({
    page,
  }) => {
    await page.goto("/shop?ready_to_ship=true");
    await expect(page.locator(".auren-product-grid > div")).toHaveCount(10);

    await page.goto("/shop?department=footwear");
    const firstCardLink = page.locator(".auren-product-grid > div a").first();
    await firstCardLink.click();
    await expect(page).toHaveURL(/\/products\//, { timeout: 15000 });
    await expect(page.locator("h1")).toBeVisible({ timeout: 15000 });
  });

  test("Main container is horizontally centered without overflow across desktop, tablet, and mobile", async ({
    page,
  }) => {
    for (const vp of [
      { width: 1440, height: 900 },
      { width: 1536, height: 900 },
      { width: 1920, height: 1080 },
      { width: 768, height: 1024 },
      { width: 390, height: 844 },
    ]) {
      await page.setViewportSize(vp);
      await page.goto("/shop?department=footwear");
      const metrics = await page.evaluate(() => {
        const vw = window.innerWidth;
        const docW = document.documentElement.scrollWidth;
        const c = document.querySelector("main .auren-container");
        const r = c ? c.getBoundingClientRect() : null;
        return {
          vw,
          docW,
          left: r ? Math.round(r.left) : null,
          right: r ? Math.round(vw - r.right) : null,
        };
      });
      expect(metrics.docW).toBeLessThanOrEqual(metrics.vw);
      expect(metrics.left).not.toBeNull();
      expect(Math.abs((metrics.left ?? 0) - (metrics.right ?? 0))).toBeLessThanOrEqual(2);
    }
  });
});
