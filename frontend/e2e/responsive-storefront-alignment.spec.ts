import { expect, test } from "@playwright/test";

const VIEWPORTS = [
  { width: 2560, height: 1440 },
  { width: 2048, height: 1280 },
  { width: 1920, height: 1080 },
  { width: 1600, height: 900 },
  { width: 1440, height: 900 },
  { width: 1366, height: 768 },
  { width: 1024, height: 768 },
  { width: 768, height: 1024 },
  { width: 390, height: 844 },
  { width: 375, height: 812 },
];

const ROUTES = [
  "/",
  "/shop",
  "/shop?department=clothing",
  "/shop?department=footwear",
  "/shop?department=accessories",
  "/shop?department=rituals",
  "/shop?department=form",
  "/products/minimal-leather-sandal",
];

test.describe("Responsive Storefront Alignment Contract", () => {
  for (const vp of VIEWPORTS) {
    test(`Symmetric centering and zero overflow at ${vp.width}x${vp.height}`, async ({
      page,
    }) => {
      test.setTimeout(90000);
      await page.setViewportSize(vp);

      for (const route of ROUTES) {
        await page.goto(route, { waitUntil: "load" });
        await expect(page.locator("main .auren-container, main .auren-container-editorial").first()).toBeVisible();
        const m = await page.evaluate(() => {
          const vw = window.innerWidth;
          const sw = document.documentElement.scrollWidth;
          const box = (el: Element | null) => {
            if (!el) return null;
            const r = el.getBoundingClientRect();
            return {
              left: Math.round(r.left),
              right: Math.round(vw - r.right),
              width: Math.round(r.width),
            };
          };
          return {
            vw,
            sw,
            header: box(document.querySelector("header .auren-container")),
            mainContainer: box(
              document.querySelector(
                "main .auren-container, main .auren-container-editorial"
              )
            ),
            grid: box(
              document.querySelector(
                ".auren-product-grid, .auren-product-grid-4, [data-testid='shop-departments-grid']"
              )
            ),
            footer: box(document.querySelector("footer .auren-container")),
          };
        });

        expect(m.sw, `${route} horizontal overflow at ${vp.width}`).toBeLessThanOrEqual(
          m.vw
        );
        expect(m.header, `${route} header missing at ${vp.width}`).not.toBeNull();
        expect(
          Math.abs((m.header?.left ?? 0) - (m.header?.right ?? 0)),
          `${route} header asymmetric at ${vp.width}`
        ).toBeLessThanOrEqual(2);

        expect(
          m.mainContainer,
          `${route} mainContainer missing at ${vp.width}`
        ).not.toBeNull();
        expect(
          Math.abs((m.mainContainer?.left ?? 0) - (m.mainContainer?.right ?? 0)),
          `${route} mainContainer asymmetric at ${vp.width}`
        ).toBeLessThanOrEqual(2);
        if (vp.width >= 1920) {
          expect(
            m.mainContainer?.width ?? 0,
            `${route} wide container should use fluid viewport width at ${vp.width}`
          ).toBeGreaterThanOrEqual(vp.width - 100);
        }

        if (m.grid) {
          expect(
            Math.abs(m.grid.left - m.grid.right),
            `${route} grid asymmetric at ${vp.width}`
          ).toBeLessThanOrEqual(2);
        }

        expect(m.footer, `${route} footer missing at ${vp.width}`).not.toBeNull();
        expect(
          Math.abs((m.footer?.left ?? 0) - (m.footer?.right ?? 0)),
          `${route} footer asymmetric at ${vp.width}`
        ).toBeLessThanOrEqual(2);
      }
    });
  }
});
