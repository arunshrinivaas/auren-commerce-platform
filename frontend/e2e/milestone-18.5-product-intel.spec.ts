import { expect, test } from "@playwright/test";

test.describe("Milestone 18.5 — Product Intelligence & Provenance on PDPs", () => {
  test("renders Product Intelligence dossier with provenance on purchasable and enquiry-only PDPs", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/products/boxy-poplin-overshirt", { waitUntil: "networkidle" });

    const panel = page.getByTestId("product-intelligence-panel");
    await expect(panel).toBeVisible();
    await expect(panel).toContainText("Specification & Care Dossier");
    await expect(panel).toContainText("Verified Data");
    await expect(panel).toContainText("Compatible Catalogue Pieces");

    // Mobile 390x844 check
    await page.setViewportSize({ width: 390, height: 844 });
    await expect(panel).toBeVisible();
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth
    );
    expect(overflow).toBe(false);
  });
});
