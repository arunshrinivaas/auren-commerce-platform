import path from "node:path";
import { expect, test } from "@playwright/test";

const SCREENSHOT_DIR = path.resolve(process.cwd(), "e2e-screenshots");

const SHOP_VIEWPORTS = [
  { name: "1920x1080", width: 1920, height: 1080, expectedCols: 5, checkDesktopNav: true },
  { name: "1440x900", width: 1440, height: 900, expectedCols: 4, checkDesktopNav: true },
  { name: "768x1024", width: 768, height: 1024, expectedCols: 2, checkDesktopNav: false },
  { name: "390x844", width: 390, height: 844, expectedCols: 1, checkDesktopNav: false },
] as const;

test.describe("Shop Page (/shop) Computed Layout & Screenshot Verification", () => {
  for (const vp of SHOP_VIEWPORTS) {
    test(`verifies /shop computed grid (${vp.expectedCols} cols), header nav spacing, and image bounds at ${vp.name}`, async ({
      page,
    }) => {
      await page.setViewportSize({ width: vp.width, height: vp.height });
      await page.goto("/shop?department=clothing&category=shirts", { waitUntil: "networkidle" });

      await expect(page.getByRole("heading", { name: "AUREN Clothing" })).toBeVisible();

      const metrics = await page.evaluate(() => {
        const grid = document.querySelector(".auren-product-grid");
        const gridStyle = grid ? window.getComputedStyle(grid) : null;
        const colCount = gridStyle
          ? gridStyle.gridTemplateColumns.trim().split(/\s+/).length
          : 0;

        const firstCard = grid?.firstElementChild as HTMLElement | null;
        const firstImg = grid?.querySelector("img") as HTMLImageElement | null;
        const cardRect = firstCard?.getBoundingClientRect();
        const imgRect = firstImg?.getBoundingClientRect();

        const nav = document.querySelector("header nav");
        const navStyle = nav ? window.getComputedStyle(nav) : null;
        const navGapPx = navStyle ? parseFloat(navStyle.columnGap || navStyle.gap || "0") : 0;

        const overflow =
          document.documentElement.scrollWidth >
          document.documentElement.clientWidth;

        return {
          colCount,
          cardWidth: cardRect?.width ?? 0,
          imgWidth: imgRect?.width ?? 0,
          navGapPx,
          overflow,
        };
      });

      expect(metrics.overflow).toBe(false);
      expect(metrics.colCount).toBe(vp.expectedCols);
      expect(metrics.cardWidth).toBeGreaterThan(0);
      expect(metrics.imgWidth).toBeGreaterThan(0);
      expect(metrics.imgWidth).toBeLessThanOrEqual(metrics.cardWidth + 1);
      if (vp.checkDesktopNav) {
        expect(metrics.navGapPx).toBeGreaterThanOrEqual(12);
        expect(metrics.cardWidth).toBeLessThan(vp.width / 2);
      }

      await page.screenshot({
        path: path.join(SCREENSHOT_DIR, `shop-${vp.name}.png`),
        fullPage: false,
      });
    });
  }
});
