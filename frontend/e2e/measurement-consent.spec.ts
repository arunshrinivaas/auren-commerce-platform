import { expect, test } from "@playwright/test";

test.describe("Milestone 8C — Measurement Profile & Consent Management", () => {
  test("manages explicit consent, encrypted profile CRUD, bounds validation, and audit history", async ({
    page,
  }) => {
    const uniqueEmail = `m8c-${Date.now()}@example.com`;

    // 1. Register a fresh isolated customer via /account
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/account");
    await page.getByRole("button", { name: "Create Account" }).click();
    await page.getByLabel("First Name").fill("Measure");
    await page.getByLabel("Last Name").fill("Tester");
    await page.getByLabel("Email").fill(uniqueEmail);
    await page.getByLabel("Password").fill("StrongPassword123!");
    await page.getByRole("button", { name: "Create Account" }).last().click();

    await expect(
      page.getByRole("link", { name: "Manage Measurements & Consent" })
    ).toBeVisible();
    await page.getByRole("link", { name: "Manage Measurements & Consent" }).click();
    await expect(page).toHaveURL(/\/account\/measurements$/);

    // 2. Verify no preselected consent checkboxes and Not Granted status
    await expect(
      page.getByTestId("consent-status-MEASUREMENT_STORAGE")
    ).toHaveText("Not Granted");
    await expect(
      page.getByTestId("consent-status-BESPOKE_PRODUCTION")
    ).toHaveText("Not Granted");

    const checkboxes = page.locator('input[type="checkbox"]');
    expect(await checkboxes.count()).toBe(2);
    expect(await checkboxes.nth(0).isChecked()).toBe(false);
    expect(await checkboxes.nth(1).isChecked()).toBe(false);

    // 3. Explicitly grant MEASUREMENT_STORAGE consent
    await checkboxes.nth(0).check();
    await page.getByRole("button", { name: "Grant Storage Consent" }).click();
    await expect(
      page.getByTestId("consent-status-MEASUREMENT_STORAGE")
    ).toHaveText("Granted");

    // 4. Validate physical bounds in browser form
    await page.getByLabel("Profile Label").fill("Atelier Base");
    await page.locator("#field-waist_cm").fill("5");
    await page.locator("#field-hip_cm").fill("96");
    await page.getByRole("button", { name: "Encrypt & Save Profile" }).click();
    await expect(
      page.getByText(/Waist must be between 60 and 150 cm/i)
    ).toBeVisible();

    // 5. Save valid encrypted measurement profile -> v1
    await page.locator("#field-waist_cm").fill("82");
    await page.getByRole("button", { name: "Encrypt & Save Profile" }).click();
    await expect(
      page.getByRole("heading", { name: "Atelier Base" })
    ).toBeVisible();
    await expect(page.getByText("v1", { exact: true })).toBeVisible();
    await expect(page.getByText("82 cm")).toBeVisible();

    // Verify zero plaintext measurements in URL or browser storage
    expect(page.url()).not.toContain("82");
    const storageDump = await page.evaluate(() => ({
      ls: JSON.stringify(localStorage),
      ss: JSON.stringify(sessionStorage),
    }));
    expect(storageDump.ls).not.toContain("waist_cm");
    expect(storageDump.ss).not.toContain("waist_cm");

    // 6. Edit profile -> increments to v2
    await page.getByRole("button", { name: "Edit" }).click();
    await page.locator("#field-waist_cm").fill("83.5");
    await page.getByRole("button", { name: "Save New Version" }).click();
    await expect(page.getByText("v2", { exact: true })).toBeVisible();
    await expect(page.getByText("83.5 cm")).toBeVisible();

    await page.screenshot({
      path: "test-results/m8c-measurements-desktop.png",
      fullPage: true,
    });

    // 7. Mobile responsiveness check (390x844)
    await page.setViewportSize({ width: 390, height: 844 });
    const mobileOverflow = await page.evaluate(
      () =>
        document.documentElement.scrollWidth >
        document.documentElement.clientWidth
    );
    expect(mobileOverflow).toBe(false);
    await page.screenshot({
      path: "test-results/m8c-measurements-mobile.png",
      fullPage: true,
    });

    // 8. Revoke MEASUREMENT_STORAGE consent -> profile purged, audit history retained
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.getByRole("button", { name: "Revoke Storage Consent" }).click();
    await page.getByRole("button", { name: /Confirm Purge & Revoke/i }).click();
    await expect(
      page.getByTestId("consent-status-MEASUREMENT_STORAGE")
    ).toHaveText("Not Granted");
    await expect(
      page.getByRole("heading", { name: "Atelier Base" })
    ).not.toBeVisible();

    // Immutable consent audit history shows GRANTED and REVOKED
    await expect(page.getByRole("cell", { name: "GRANTED" })).toBeVisible();
    await expect(page.getByRole("cell", { name: "REVOKED" })).toBeVisible();
  });
});
