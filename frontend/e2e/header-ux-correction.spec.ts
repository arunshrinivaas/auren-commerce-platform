import { expect, test } from "@playwright/test";

const WIDTHS = [1440, 1280, 1180, 1024, 768, 430, 375, 320];
const ARTIFACT_DIR =
  "/Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba";

test.describe("Final Header UX Correction (8 Viewports)", () => {
  test("removes global assistant launcher, restores original navbar, and verifies 3-dot overflow menu across all 8 widths", async ({
    page,
  }) => {
    for (const width of WIDTHS) {
      await page.setViewportSize({ width, height: 900 });
      await page.goto("/", { waitUntil: "domcontentloaded" });

      // 1. No global floating assistant launcher
      await expect(page.getByTestId("auren-assistant-trigger")).toHaveCount(0);

      // 2. Zero horizontal overflow
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth > window.innerWidth + 1
      );
      expect(overflow, `Horizontal overflow at ${width}px`).toBe(false);

      // 3. Wordmark non-overlap with left nav & right utilities
      const overlap = await page.evaluate(() => {
        const logo = document.querySelector('header a[href="/"]');
        if (!logo) return true;
        const lr = logo.getBoundingClientRect();
        const items = Array.from(
          document.querySelectorAll("header nav a, header button")
        );
        return items.some((el) => {
          const r = el.getBoundingClientRect();
          if (r.width === 0 || r.height === 0) return false;
          if (el === logo) return false;
          return r.right > lr.left + 2 && r.left < lr.right - 2;
        });
      });
      expect(overlap, `Header overlap at ${width}px`).toBe(false);

      // 4. Right-side 3-dot overflow menu visible and accessible
      const overflowBtn = page.getByTestId("header-overflow-menu-btn");
      await expect(overflowBtn).toBeVisible();

      if (width === 1440 || width === 1024 || width === 375) {
        await overflowBtn.click();
        const menu = page.getByTestId("header-overflow-menu");
        await expect(menu).toBeVisible();
        await expect(menu).toContainText("3D Virtual Try-On");
        await expect(menu).toContainText("Digital Wardrobe");
        await page.keyboard.press("Escape");
        await expect(menu).toBeHidden();
      }

      await page.screenshot({ path: `${ARTIFACT_DIR}/header_${width}.png` });
    }
  });
});
