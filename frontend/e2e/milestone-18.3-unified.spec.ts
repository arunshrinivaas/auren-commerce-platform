import { expect, test } from "@playwright/test";

test.describe("Milestone 18.3 — Unified Customer Intelligence & Occasion Optimisation", () => {
  test("account unified intelligence panel optimises occasion outfit and records feedback on desktop & mobile", async ({
    page,
  }) => {
    const email = `m183-${Date.now()}@example.com`;
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/account");

    // Register new customer
    await page.getByRole("button", { name: /Create Account/i }).click();
    await page.fill("#auth-first-name", "Unified");
    await page.fill("#auth-last-name", "Shopper");
    await page.fill("#auth-email", email);
    await page.fill("#auth-password", "StrongPassword123!");
    await Promise.all([
      page.waitForResponse(
        (res) => res.url().includes("/auth/register") && res.status() < 400
      ),
      page.locator('form button[type="submit"]').click(),
    ]);

    const panel = page.getByTestId("unified-intelligence-panel");
    await expect(panel).toBeVisible();

    // Optimise an occasion outfit
    await page.getByTestId("unified-occasion-input").fill("Business Presentation");
    await page.getByTestId("unified-budget-input").fill("25000");
    await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes("/intelligence/unified/occasion-outfit") &&
          res.status() < 400
      ),
      page.getByTestId("unified-occasion-submit").click(),
    ]);
    await expect(page.getByTestId("unified-occasion-result")).toBeVisible();

    // Submit feedback
    await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes("/intelligence/unified/feedback") &&
          res.status() < 400
      ),
      page.getByTestId("unified-feedback-useful").click(),
    ]);
    await expect(page.getByTestId("unified-feedback-status")).toBeVisible();

    // Mobile 390x844 check
    await page.setViewportSize({ width: 390, height: 844 });
    await expect(panel).toBeVisible();
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth
    );
    expect(overflow).toBe(false);
  });
});
