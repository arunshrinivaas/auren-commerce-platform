import { expect, test } from "@playwright/test";

test.describe("Milestone 12 — Customer-Facing Authenticity & Production Experience", () => {
  test("excludes demo reviews, displays refined empty state, and supports product enquiry without prototype copy", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });

    // 1. Approved RTW product: no Demo Reviews, no Demo badges, refined empty state
    await page.goto("/products/boxy-poplin-overshirt", { waitUntil: "networkidle" });
    await expect(page.getByTestId("demo-reviews-badge")).toHaveCount(0);
    await expect(page.getByTestId("demo-reviews-disclosure")).toHaveCount(0);
    await expect(page.getByText("Demo Reviews")).toHaveCount(0);
    await expect(page.getByTestId("reviews-empty-state")).toContainText("Be the first to share your experience.");

    // 2. Unfulfilled product: no Design Preview or Currently unavailable; Enquire about this piece works
    await page.goto("/products/daily-facial-cleanser", { waitUntil: "networkidle" });
    await expect(page.getByText("Design Preview")).toHaveCount(0);
    await expect(page.getByText("Currently unavailable")).toHaveCount(0);
    await expect(page.getByTestId("enquire-button")).toBeVisible();
    await expect(page.getByRole("button", { name: "Add to Bag" })).toHaveCount(0);

    await page.getByTestId("enquire-button").click();
    const form = page.getByTestId("enquiry-form");
    await expect(form).toBeVisible();
    await form.locator('input[type="text"]').fill("Aarav Mehta");
    await form.locator('input[type="email"]').fill("aarav.m12@example.com");
    await form.locator("textarea").fill("Please notify me when batch stock is confirmed.");
    await form.locator('input[type="checkbox"]').check();
    await form.getByRole("button", { name: "Submit Enquiry" }).click();
    await expect(page.getByTestId("enquiry-success")).toBeVisible();
  });

  test("Shop departments and mobile 390px layout have zero prototype copy and zero overflow", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/shop?department=rituals", { waitUntil: "networkidle" });
    await expect(page.getByText("Design Preview")).toHaveCount(0);
    await expect(page.getByText("Currently unavailable")).toHaveCount(0);

    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 1
    );
    expect(overflow).toBe(false);
  });
});
