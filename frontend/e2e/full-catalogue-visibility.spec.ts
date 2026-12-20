import { expect, test } from "@playwright/test";

test.describe("Milestone 8.1: Full 100-Product Storefront Visibility", () => {
  test("All 5 departments expose exact 100 products with zero Coming Soon labels", async ({
    page,
    request,
  }) => {
    const expected: Record<string, number> = {
      clothing: 35,
      form: 5,
      rituals: 20,
      footwear: 10,
      accessories: 30,
    };

    let total = 0;
    for (const [dept, count] of Object.entries(expected)) {
      const res = await request.get(
        `http://localhost:8000/api/v1/products?department=${dept}&page_size=100`
      );
      expect(res.ok()).toBeTruthy();
      const body = await res.json();
      expect(body.total).toBe(count);
      total += body.total;

      for (const item of body.items) {
        if (item.approval_status === "COMING_SOON") {
          expect(item.availability_state).toBe("UNAVAILABLE");
          expect(item.is_purchasable).toBe(false);
        }
      }
    }
    expect(total).toBe(100);

    // Verify /shop has zero "Coming Soon" text
    await page.goto("/shop", { waitUntil: "networkidle" });
    await expect(page.locator("body")).not.toContainText("Coming Soon");

    // Verify unfulfilled PDP shows Currently unavailable & disabled purchase
    await page.goto("/products/penny-loafer", { waitUntil: "networkidle" });
    await expect(page.locator("body")).not.toContainText("Coming Soon");
    await expect(page.getByTestId("pdp-unavailable-badge")).toHaveText(
      "By Enquiry"
    );
    await expect(page.getByTestId("unavailable-panel")).toBeVisible();

    // Verify approved PDP remains purchasable
    await page.goto("/products/boxy-poplin-overshirt", {
      waitUntil: "networkidle",
    });
    await expect(page.getByTestId("pdp-unavailable-badge")).toBeHidden();
  });
});
