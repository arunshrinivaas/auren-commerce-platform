import { expect, test } from "@playwright/test";

const ARTIFACT_DIR =
  "/Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba";

test.describe("Fit & Size Guidance", () => {
  test("Clothing PDP: Size Guide, Find Your Fit, privacy check, and screenshot", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/products/boxy-poplin-overshirt", {
      waitUntil: "networkidle",
    });

    const openBtn = page.getByTestId("open-size-guide");
    await expect(openBtn).toBeVisible();
    await openBtn.click();

    const drawer = page.getByTestId("fit-guide-drawer");
    await expect(drawer).toBeVisible();
    await expect(drawer).toContainText("Body Measurement Guidance (cm)");
    await expect(drawer).toContainText("Body Guide Only");

    await drawer.getByRole("button", { name: "Find Your Fit" }).click();
    await page.locator("#fit-input-chest_cm").fill("98");
    await drawer.getByRole("button", { name: "Calculate Fit" }).click();

    const result = page.getByTestId("fit-recommendation-result");
    await expect(result).toBeVisible();
    await expect(result).toContainText("Recommended Size: M");

    await page.screenshot({
      path: `${ARTIFACT_DIR}/fit_guide_clothing_1440.png`,
      fullPage: false,
    });

    const privacy = await page.evaluate(() => {
      const ls = JSON.stringify(window.localStorage);
      const ss = JSON.stringify(window.sessionStorage);
      return {
        url: window.location.href,
        lsHasChest: ls.includes("chest_cm") || ls.includes('"98"'),
        ssHasChest: ss.includes("chest_cm") || ss.includes('"98"'),
      };
    });
    expect(privacy.url).not.toContain("chest_cm");
    expect(privacy.url).not.toContain("98");
    expect(privacy.lsHasChest).toBe(false);
    expect(privacy.ssHasChest).toBe(false);

    await drawer.getByRole("button", { name: "Select Size M" }).click();
    await expect(drawer).toBeHidden();
  });

  test("Footwear PDP: UK sizing, Foot Length guidance, and Find Your Fit", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/products/penny-loafer", { waitUntil: "networkidle" });

    await page.getByTestId("open-size-guide").click();
    const drawer = page.getByTestId("fit-guide-drawer");
    await expect(drawer).toBeVisible();
    await expect(drawer).toContainText("UK FOOTWEAR");
    await expect(drawer).toContainText("Unavailable");

    await drawer.getByRole("button", { name: "Find Your Fit" }).click();
    await page.locator("#fit-input-foot_length_cm").fill("27.3");
    await drawer.getByRole("button", { name: "Calculate Fit" }).click();

    const result = page.getByTestId("fit-recommendation-result");
    await expect(result).toBeVisible();
    await expect(result).toContainText("Recommended Size: UK 9");

    await page.screenshot({
      path: `${ARTIFACT_DIR}/fit_guide_footwear_1440.png`,
      fullPage: false,
    });
  });

  test("Form Underwear PDPs: differentiated cuts between Woven Boxer and Boxer Brief", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });

    await page.goto("/products/classic-woven-boxer", {
      waitUntil: "networkidle",
    });
    await page.getByTestId("open-size-guide").click();
    const boxerDrawer = page.getByTestId("fit-guide-drawer");
    await expect(boxerDrawer).toBeVisible();
    await expect(boxerDrawer).toContainText("Relaxed Fit");

    await page.screenshot({
      path: `${ARTIFACT_DIR}/fit_guide_form_boxer_1440.png`,
      fullPage: false,
    });

    await page.goto("/products/premium-boxer-brief", {
      waitUntil: "networkidle",
    });
    await page.getByTestId("open-size-guide").click();
    const briefDrawer = page.getByTestId("fit-guide-drawer");
    await expect(briefDrawer).toBeVisible();
    await expect(briefDrawer).toContainText("Regular Fit");
    await expect(briefDrawer).toContainText("Contoured mid-thigh boxer brief");
  });

  test("Mobile 390x844: Fit & Size drawer fits without horizontal overflow", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/products/boxy-poplin-overshirt", {
      waitUntil: "networkidle",
    });

    await page.getByTestId("open-size-guide").click();
    const drawer = page.getByTestId("fit-guide-drawer");
    await expect(drawer).toBeVisible();

    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth
    );
    expect(overflow).toBe(false);

    await page.screenshot({
      path: `${ARTIFACT_DIR}/fit_guide_mobile_390.png`,
      fullPage: false,
    });
  });
});
