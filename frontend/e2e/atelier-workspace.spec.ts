import { expect, test } from "@playwright/test";

test.describe("Milestone 8F — Atelier Staff Workspace", () => {
  test("blocks unauthenticated and customer access to /atelier/workspace and renders responsive denied states", async ({
    page,
  }) => {
    // 1. Unauthenticated access -> Staff Sign In Required
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/atelier/workspace");
    await expect(
      page.getByRole("heading", { name: "Staff Sign In Required" })
    ).toBeVisible();

    // 2. Register normal customer -> Atelier Staff Access Required (RBAC enforced)
    const uniqueEmail = `m8f-cust-${Date.now()}@example.com`;
    await page.goto("/account");
    await page.getByRole("button", { name: "Create Account" }).click();
    await page.getByLabel("First Name").fill("Normal");
    await page.getByLabel("Last Name").fill("Customer");
    await page.getByLabel("Email").fill(uniqueEmail);
    await page.getByLabel("Password").fill("StrongPassword123!");
    await page.getByRole("button", { name: "Create Account" }).last().click();
    await expect(page.getByText(uniqueEmail)).toBeVisible();

    await page.goto("/atelier/workspace");
    await expect(
      page.getByRole("heading", { name: "Atelier Staff Access Required" })
    ).toBeVisible();

    const desktopOverflow = await page.evaluate(
      () =>
        document.documentElement.scrollWidth >
        document.documentElement.clientWidth
    );
    expect(desktopOverflow).toBe(false);

    await page.screenshot({
      path: "test-results/m8f-workspace-denied-desktop.png",
      fullPage: true,
    });

    // 3. Mobile responsiveness check (390x844)
    await page.setViewportSize({ width: 390, height: 844 });
    const mobileOverflow = await page.evaluate(
      () =>
        document.documentElement.scrollWidth >
        document.documentElement.clientWidth
    );
    expect(mobileOverflow).toBe(false);

    await page.screenshot({
      path: "test-results/m8f-workspace-denied-mobile.png",
      fullPage: true,
    });
  });
});
