import { expect, test } from "@playwright/test";

const VIEWPORTS = [
  { name: "1440x900", width: 1440, height: 900 },
  { name: "1280x800", width: 1280, height: 800 },
  { name: "1024x768", width: 1024, height: 768 },
  { name: "768x1024", width: 768, height: 1024 },
  { name: "390x844", width: 390, height: 844 },
  { name: "360x800", width: 360, height: 800 },
];

test.describe("Milestone 18.5 — Agent-Led Fit Drawer, Autonomous Panels & No Chatbot UI", () => {
  test("no chatbot UI or floating launchers anywhere in storefront", async ({ page }) => {
    for (const url of ["/", "/shop", "/products/fine-merino-crewneck", "/concierge"]) {
      await page.goto(url, { waitUntil: "networkidle" });
      await expect(page.getByTestId("pdp-ask-assistant-btn")).toHaveCount(0);
      await expect(page.locator("text=AUREN ASSISTANT")).toHaveCount(0);
      await expect(page.locator("textarea[placeholder*='Ask']")).toHaveCount(0);
    }
  });

  test("PDP autonomous intelligence panels, fit drawer stacking, scroll lock & 6-viewport visual check", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/products/fine-merino-crewneck", { waitUntil: "networkidle" });

    // Autonomous Colour Notes & Product Intelligence visible
    await expect(page.getByTestId("pdp-colour-notes")).toBeVisible();
    await expect(page.getByTestId("product-intelligence-panel")).toBeVisible();

    // Scroll down first to test scroll lock & scroll restoration
    await page.evaluate(() => window.scrollTo(0, 320));
    await page.waitForTimeout(150);
    const scrollBefore = await page.evaluate(() => window.scrollY);

    // Open Fit Drawer
    await page.getByTestId("open-size-guide").click();
    const drawer = page.getByTestId("fit-guide-drawer");
    await expect(drawer).toBeVisible();
    const closeBtn = page.getByTestId("fit-drawer-close");
    await expect(closeBtn).toBeVisible();

    // Verify body scroll locked while open
    const bodyPos = await page.evaluate(() => document.body.style.position);
    expect(bodyPos).toBe("fixed");

    // Verify drawer never overlaps primary header
    const headerBox = await page.locator("header").first().boundingBox();
    const drawerBox = await drawer.boundingBox();
    expect(headerBox).not.toBeNull();
    expect(drawerBox).not.toBeNull();
    expect(drawerBox!.y).toBeGreaterThanOrEqual(Math.floor(headerBox!.y + headerBox!.height) - 2);

    // Switch to Guided Video Fit tab & verify collapsed Manual Tape Exception
    await page.getByTestId("fit-tab-finder").click();
    await expect(page.getByTestId("manual-tape-exception")).toBeVisible();

    // Escape key closes drawer and restores scroll
    await page.keyboard.press("Escape");
    await expect(drawer).toHaveCount(0);
    const scrollAfter = await page.evaluate(() => window.scrollY);
    expect(Math.abs(scrollAfter - scrollBefore)).toBeLessThanOrEqual(4);

    // Backdrop click closes drawer
    await page.getByTestId("open-size-guide").click();
    await expect(drawer).toBeVisible();
    await page.mouse.click(10, Math.round((drawerBox!.y || 80) + 40));
    await expect(drawer).toHaveCount(0);

    // Capture all 6 required viewports with drawer open
    for (const vp of VIEWPORTS) {
      await page.setViewportSize({ width: vp.width, height: vp.height });
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.getByTestId("open-size-guide").click();
      await expect(page.getByTestId("fit-guide-drawer")).toBeVisible();
      await expect(page.getByTestId("fit-drawer-close")).toBeVisible();
      await page.waitForTimeout(250);
      await page.screenshot({
        path: `/Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/m185_drawer_${vp.name}.png`,
      });
      await page.getByTestId("fit-drawer-close").click();
      await expect(page.getByTestId("fit-guide-drawer")).toHaveCount(0);
    }
  });
});
