import { expect, test } from "@playwright/test";

const ARTIFACT_DIR =
  "/Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba";

test.describe("Recently Viewed & Product Comparison", () => {
  test("PDP visit tracking, Recently Viewed shelf, and Clear History", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });

    const rvPost = page.waitForResponse(
      (res) =>
        res.url().includes("/api/commerce/discovery/recently-viewed") &&
        res.request().method() === "POST"
    );
    await page.goto("/products/boxy-poplin-overshirt", {
      waitUntil: "networkidle",
    });
    await rvPost;

    await page.goto("/products/fine-merino-crewneck", {
      waitUntil: "networkidle",
    });
    const shelf = page.getByTestId("recently-viewed-section");
    await expect(shelf).toBeVisible();
    await expect(
      page.getByTestId("recently-viewed-item-boxy-poplin-overshirt")
    ).toBeVisible();

    await page.getByTestId("clear-recently-viewed").click();
    await expect(page.getByTestId("recently-viewed-empty")).toBeVisible();
  });

  test("Card + PDP comparison, tray persistence, /compare category specs, and mobile", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });

    // 1. Add first item from product card on /shop
    await page.goto("/shop?q=Boxy%20Poplin", { waitUntil: "networkidle" });
    await page
      .getByTestId("compare-card-toggle-boxy-poplin-overshirt")
      .click();
    await expect(page.getByTestId("comparison-tray")).toBeVisible();
    await expect(page.getByTestId("comparison-tray-count")).toHaveText(
      "(1/4)"
    );

    // 2. Add second item from PDP
    await page.goto("/products/fine-merino-crewneck", {
      waitUntil: "networkidle",
    });
    await page.getByTestId("compare-toggle-fine-merino-crewneck").click();
    await expect(page.getByTestId("comparison-tray-count")).toHaveText(
      "(2/4)"
    );

    // 3. Reload to confirm guest persistence
    await page.reload({ waitUntil: "networkidle" });
    await expect(page.getByTestId("comparison-tray-count")).toHaveText(
      "(2/4)"
    );

    // 4. Open /compare
    await page.getByTestId("comparison-tray-open").click();
    await expect(page).toHaveURL(/\/compare$/);

    const table = page.getByTestId("compare-table");
    await expect(table).toBeVisible();
    await expect(
      page.getByTestId("compare-col-boxy-poplin-overshirt")
    ).toBeVisible();
    await expect(
      page.getByTestId("compare-col-fine-merino-crewneck")
    ).toBeVisible();
    await expect(page.getByTestId("compare-row-material")).toBeVisible();
    await expect(page.getByTestId("compare-row-sleeve")).toContainText(
      "Not specified"
    );

    await page.screenshot({
      path: `${ARTIFACT_DIR}/compare_page_1440.png`,
      fullPage: false,
    });

    // 5. Mobile 390x844 check
    await page.setViewportSize({ width: 390, height: 844 });
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth
    );
    expect(overflow).toBe(false);

    await page.screenshot({
      path: `${ARTIFACT_DIR}/compare_mobile_390.png`,
      fullPage: false,
    });

    // 6. Clear all
    await page.getByTestId("compare-clear-all").click();
    await expect(page.getByTestId("compare-empty-state")).toBeVisible();
  });
});
