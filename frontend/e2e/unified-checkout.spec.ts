import { expect, test } from "@playwright/test";

test.describe("Milestone 8E — Unified Cart, Checkout & Order Confirmation", () => {
  test("completes RTW checkout, displays fulfilment & tax on confirmation, and verifies responsive layout", async ({
    page,
  }) => {
    const uniqueEmail = `m8e-${Date.now()}@example.com`;

    // 1. Register customer so order appears in /account Order History
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/account");
    await page.getByRole("button", { name: "Create Account" }).click();
    await page.getByLabel("First Name").fill("Unified");
    await page.getByLabel("Last Name").fill("Shopper");
    await page.getByLabel("Email").fill(uniqueEmail);
    await page.getByLabel("Password").fill("StrongPassword123!");
    await page.getByRole("button", { name: "Create Account" }).last().click();
    await expect(page.getByText(uniqueEmail)).toBeVisible();

    // 2. Add RTW item to bag
    await page.goto("/products/boxy-poplin-overshirt");
    await page.getByRole("button", { name: "Select size M" }).click();
    await page.getByRole("button", { name: "Add to Bag" }).click();
    await expect(page.getByRole("dialog")).toBeVisible();

    // 3. Proceed to Checkout
    await page
      .getByRole("dialog")
      .getByRole("link", { name: /Checkout/i })
      .click();
    await expect(page).toHaveURL(/\/checkout$/);
    await expect(
      page.getByText(/Payment Preview Notice/i)
    ).toBeVisible();

    await page.getByLabel("Address Line 1 *").fill("42 Marine Drive");
    await page.getByLabel("City *").fill("Mumbai");
    await page.getByLabel("State *").fill("Maharashtra");
    await page.getByLabel("PIN Code *").fill("400001");

    await page.getByRole("button", { name: "Complete Order" }).click();

    // 4. Verify Order Confirmation page
    await expect(page).toHaveURL(/\/orders\/AUR-/);
    await expect(page.getByText("Ready-to-Wear")).toBeVisible();
    await expect(page.getByText("Estimated Tax")).toBeVisible();
    await expect(page.getByText(/SIMULATED_PAID/i)).toBeVisible();
    await expect(
      page.getByText(/Prepared for standard dispatch/i)
    ).toBeVisible();

    const desktopOverflow = await page.evaluate(
      () =>
        document.documentElement.scrollWidth >
        document.documentElement.clientWidth
    );
    expect(desktopOverflow).toBe(false);

    await page.screenshot({
      path: "test-results/m8e-order-confirmation-desktop.png",
      fullPage: true,
    });

    // 5. Mobile responsiveness on Order Confirmation
    await page.setViewportSize({ width: 390, height: 844 });
    const mobileOverflow = await page.evaluate(
      () =>
        document.documentElement.scrollWidth >
        document.documentElement.clientWidth
    );
    expect(mobileOverflow).toBe(false);

    await page.screenshot({
      path: "test-results/m8e-order-confirmation-mobile.png",
      fullPage: true,
    });

    // 6. Verify order appears in Account Order History
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/account");
    await expect(page.getByText(/Order History \(1\)/i)).toBeVisible();
    await expect(page.getByText(/1 item/i)).toBeVisible();
  });
});
