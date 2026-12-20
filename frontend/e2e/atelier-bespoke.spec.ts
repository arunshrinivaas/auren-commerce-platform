import { expect, test } from "@playwright/test";

test.describe("Milestone 8D — Atelier Bespoke Customer Experience", () => {
  test("displays Atelier Bespoke landing page, service distinction, and honest empty state", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/bespoke");

    await expect(
      page.getByRole("heading", { name: /Individually Patterned/i })
    ).toBeVisible();
    await expect(
      page.getByRole("heading", { name: /From Consultation to Handcrafted Garment/i })
    ).toBeVisible();
    await expect(
      page.getByText(/Atelier Bespoke seasonal commissions are currently in curation review/i)
    ).toBeVisible();

    const desktopOverflow = await page.evaluate(
      () =>
        document.documentElement.scrollWidth >
        document.documentElement.clientWidth
    );
    expect(desktopOverflow).toBe(false);

    await page.screenshot({
      path: "test-results/m8d-bespoke-desktop.png",
      fullPage: true,
    });

    await page.setViewportSize({ width: 390, height: 844 });
    const mobileOverflow = await page.evaluate(
      () =>
        document.documentElement.scrollWidth >
        document.documentElement.clientWidth
    );
    expect(mobileOverflow).toBe(false);

    await page.screenshot({
      path: "test-results/m8d-bespoke-mobile.png",
      fullPage: true,
    });
  });

  test("navigates to customer commissions dashboard and handles missing commission cleanly", async ({
    page,
  }) => {
    const uniqueEmail = `m8d-${Date.now()}@example.com`;
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/account");
    await page.getByRole("button", { name: "Create Account" }).click();
    await page.getByLabel("First Name").fill("Bespoke");
    await page.getByLabel("Last Name").fill("Client");
    await page.getByLabel("Email").fill(uniqueEmail);
    await page.getByLabel("Password").fill("StrongPassword123!");
    await page.getByRole("button", { name: "Create Account" }).last().click();

    await expect(
      page.getByRole("link", { name: "View Bespoke Commissions" })
    ).toBeVisible();
    await page.getByRole("link", { name: "View Bespoke Commissions" }).click();
    await expect(page).toHaveURL(/\/account\/commissions$/);
    await expect(
      page.getByText(/You have no Atelier Bespoke commissions yet/i)
    ).toBeVisible();

    await page.goto("/account/commissions/non-existent-id");
    await expect(
      page.getByText(/Bespoke commission not found|Commission not found/i)
    ).toBeVisible();
  });
});
