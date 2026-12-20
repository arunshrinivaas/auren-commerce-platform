import fs from "node:fs";
import path from "node:path";
import { expect, test } from "@playwright/test";

const VIEWPORTS = [
  { name: "1920x1080", width: 1920, height: 1080 },
  { name: "1440x900", width: 1440, height: 900 },
  { name: "1050x800", width: 1050, height: 800 },
  { name: "768x1024", width: 768, height: 1024 },
  { name: "390x844", width: 390, height: 844 },
] as const;

const SCREENSHOT_DIR = path.resolve(process.cwd(), "e2e-screenshots");

test.describe("Responsive Layout & Screenshot Verification", () => {
  test.beforeAll(() => {
    fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
  });

  for (const vp of VIEWPORTS) {
    test(`verify layout, zero overflow, and capture screenshots at ${vp.name}`, async ({
      page,
    }) => {
      await page.setViewportSize({ width: vp.width, height: vp.height });

      const assertNoOverflow = async () => {
        const overflow = await page.evaluate(
          () =>
            document.documentElement.scrollWidth >
            document.documentElement.clientWidth
        );
        expect(overflow).toBe(false);
      };

      // 1. Homepage
      await page.goto("/");
      await assertNoOverflow();
      await page.screenshot({
        path: path.join(SCREENSHOT_DIR, `home-${vp.name}.png`),
        fullPage: false,
      });

      // 2. New Arrivals
      await page.goto("/new-arrivals");
      await assertNoOverflow();
      await page.screenshot({
        path: path.join(SCREENSHOT_DIR, `new-arrivals-${vp.name}.png`),
        fullPage: false,
      });

      // 3. Product Detail (initial)
      await page.goto("/products/boxy-poplin-overshirt");
      await assertNoOverflow();
      await page.screenshot({
        path: path.join(SCREENSHOT_DIR, `pdp-initial-${vp.name}.png`),
        fullPage: false,
      });

      // 4. Product Detail after colour selection (Charcoal)
      await page
        .getByRole("button", { name: "Select colour Charcoal" })
        .click();
      await expect(page.getByTestId("variant-reference-notice")).toBeVisible();
      await assertNoOverflow();
      await page.screenshot({
        path: path.join(SCREENSHOT_DIR, `pdp-color-switch-${vp.name}.png`),
        fullPage: false,
      });

      // 5. Switch back to Warm White, select size, add to bag -> Cart & Checkout
      await page
        .getByRole("button", { name: "Select colour Warm White" })
        .click();
      await page.getByRole("button", { name: "Select size M", exact: true }).click();
      await page.getByRole("button", { name: "Add to Bag" }).click();
      await expect(
        page.getByRole("dialog", { name: "Shopping bag" })
      ).toBeVisible();

      await page.goto("/cart");
      await assertNoOverflow();
      await page.screenshot({
        path: path.join(SCREENSHOT_DIR, `cart-${vp.name}.png`),
        fullPage: false,
      });

      await page.goto("/checkout");
      await assertNoOverflow();
      await page.screenshot({
        path: path.join(SCREENSHOT_DIR, `checkout-${vp.name}.png`),
        fullPage: false,
      });
    });
  }
});
