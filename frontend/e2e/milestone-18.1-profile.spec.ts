import { expect, test } from "@playwright/test";

test.describe("Milestone 18.1 — Customer Profile & Intelligence Dashboard", () => {
  test("customer manages 6-category profile, body measurements, consents, and reset on desktop & mobile", async ({
    page,
  }) => {
    const email = `m181-${Date.now()}@example.com`;
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/account");

    // Register new customer
    await page.getByRole("button", { name: /Create Account/i }).click();
    await page.fill("#auth-first-name", "Arjun");
    await page.fill("#auth-last-name", "Rao");
    await page.fill("#auth-email", email);
    await page.fill("#auth-password", "StrongPassword123!");
    await page.locator('form button[type="submit"]').click();

    const dashboard = page.getByTestId("profile-intelligence-dashboard");
    await expect(dashboard).toBeVisible();

    // Update style & material preferences
    await dashboard.getByRole("button", { name: "Architectural", exact: true }).click();
    await dashboard.getByRole("button", { name: "Cotton Poplin", exact: true }).click();
    await dashboard.getByTestId("save-profile-prefs-btn").click();
    await expect(page.getByText(/Profile intelligence preferences saved/i)).toBeVisible();

    // Enable MEASUREMENT_STORAGE consent and save body measurements
    const measConsentBtn = dashboard.getByTestId("consent-toggle-MEASUREMENT_STORAGE");
    await measConsentBtn.click();
    await expect(measConsentBtn).toHaveText("Enabled");
    await dashboard.getByTestId("save-body-profile-btn").click();
    await expect(page.getByText(/Validated body profile saved/i)).toBeVisible();

    // Mobile 390x844 overflow check & reset preferences
    await page.setViewportSize({ width: 390, height: 844 });
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth
    );
    expect(overflow).toBe(false);

    await dashboard.getByTestId("reset-profile-prefs-btn").click();
    await expect(page.getByText(/Personalisation preferences reset/i)).toBeVisible();
  });
});
