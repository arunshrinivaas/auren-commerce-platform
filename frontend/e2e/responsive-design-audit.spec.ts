import { expect, test } from "@playwright/test";

const VIEWPORTS: Array<{ name: string; width: number; height: number }> = [
  { name: "small-mobile", width: 320, height: 568 },
  { name: "standard-mobile", width: 375, height: 812 },
  { name: "large-mobile", width: 430, height: 932 },
  { name: "mobile-landscape", width: 844, height: 390 },
  { name: "small-tablet", width: 768, height: 1024 },
  { name: "large-tablet", width: 1024, height: 1366 },
  { name: "laptop", width: 1280, height: 800 },
  { name: "standard-desktop", width: 1440, height: 900 },
  { name: "large-desktop", width: 1920, height: 1080 },
  { name: "4k-tv", width: 2560, height: 1440 },
  { name: "ultrawide", width: 3440, height: 1440 },
];

const ARTIFACT_DIR =
  "/Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba";

test.describe("Global Responsive Design Audit (11 Viewports + Continuous Resize)", () => {
  test("all 11 viewports pass zero-overflow, header non-overlap, and PDP gallery/purchase layout checks", async ({
    page,
  }) => {
    for (const vp of VIEWPORTS) {
      await page.setViewportSize({ width: vp.width, height: vp.height });

      // 1. Homepage & Header non-overlap
      await page.goto("/", { waitUntil: "domcontentloaded" });
      const homeOverflow = await page.evaluate(
        () => document.documentElement.scrollWidth > window.innerWidth + 1
      );
      expect(homeOverflow, `Home overflow at ${vp.name}`).toBe(false);

      // Verify wordmark does not overlap left or right header items
      const headerOverlap = await page.evaluate(() => {
        const logo = document.querySelector('header a[href="/"]');
        if (!logo) return false;
        const lr = logo.getBoundingClientRect();
        const links = Array.from(document.querySelectorAll("header nav a"));
        return links.some((el) => {
          const r = el.getBoundingClientRect();
          if (r.width === 0 || r.height === 0) return false;
          return r.right > lr.left + 2 && r.left < lr.right - 2;
        });
      });
      expect(headerOverlap, `Header overlap at ${vp.name}`).toBe(false);

      if (vp.width === 1024) {
        await page.screenshot({ path: `${ARTIFACT_DIR}/resp_home_1024.png` });
      }

      // 2. PDP layout & gallery containment
      await page.goto("/products/boxy-poplin-overshirt", {
        waitUntil: "domcontentloaded",
      });
      const pdpOverflow = await page.evaluate(
        () => document.documentElement.scrollWidth > window.innerWidth + 1
      );
      expect(pdpOverflow, `PDP overflow at ${vp.name}`).toBe(false);

      const mainImgBox = await page
        .getByTestId("gallery-main-image")
        .boundingBox();
      expect(mainImgBox, `Main gallery missing at ${vp.name}`).not.toBeNull();
      expect(mainImgBox!.width).toBeGreaterThan(180);
      expect(mainImgBox!.x + mainImgBox!.width).toBeLessThanOrEqual(
        vp.width + 2
      );

      await expect(page.getByTestId("purchase-panel")).toBeVisible();

      if ([375, 1024, 1440, 2560, 3440].includes(vp.width)) {
        await page.screenshot({
          path: `${ARTIFACT_DIR}/resp_pdp_${vp.width}.png`,
        });
      }
    }
  });

  test("continuous Safari-style window resizing preserves PDP & 3D Try-On layout without overflow", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/products/boxy-poplin-overshirt", {
      waitUntil: "networkidle",
    });

    for (const width of [1440, 1280, 1180, 1024, 960, 768, 540, 375]) {
      await page.setViewportSize({ width, height: 820 });
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth > window.innerWidth + 1
      );
      expect(overflow, `Continuous resize overflow at ${width}px`).toBe(false);
    }

    // Also verify 3D Try-On at mobile landscape (844x390)
    await page.setViewportSize({ width: 844, height: 390 });
    await page.goto("/intelligence/tryon", { waitUntil: "domcontentloaded" });
    const tryonOverflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 1
    );
    expect(tryonOverflow).toBe(false);
    await page.screenshot({ path: `${ARTIFACT_DIR}/resp_tryon_844x390.png` });
  });
});
