import { expect, test } from "@playwright/test";

test.describe("Milestone 13.5 — Post-Purchase Care Agent", () => {
  test("displays purchased items, verified care, care assistant, consented reminders, history, and mobile 390px layout", async ({
    page,
  }) => {
    const uniqueEmail = `care-e2e-${Date.now()}@example.com`;
    await page.setViewportSize({ width: 1440, height: 900 });

    // 1. Register customer
    await page.goto("/account", { waitUntil: "networkidle" });
    await page.getByRole("button", { name: "Create Account" }).click();
    await page.getByLabel("First Name").fill("Care");
    await page.getByLabel("Last Name").fill("Client");
    await page.getByLabel("Email").fill(uniqueEmail);
    await page.getByLabel("Password").fill("StrongPassword123!");
    await page.getByRole("button", { name: "Create Account" }).last().click();
    await expect(page.getByText(uniqueEmail)).toBeVisible();

    // 2. Place a real RTW order via BFF API using authenticated session cookies
    const prodRes = await page.request.get(
      "/api/commerce/products/fine-merino-crewneck"
    );
    expect(prodRes.ok()).toBe(true);
    const prodData = await prodRes.json();
    const inStockVariant = prodData.variants.find(
      (v: { stock_quantity: number }) => v.stock_quantity > 0
    );
    expect(inStockVariant).toBeTruthy();

    const addRes = await page.request.post("/api/commerce/cart/items", {
      data: { variant_id: inStockVariant.id, quantity: 1 },
    });
    expect(addRes.ok()).toBe(true);

    const checkoutRes = await page.request.post("/api/commerce/checkout", {
      data: {
        email: uniqueEmail,
        shipping_method: "Standard",
        shipping_address: {
          recipient_name: "Care Client",
          line1: "42 Marine Drive",
          city: "Mumbai",
          state: "Maharashtra",
          postal_code: "400001",
          country: "IN",
          phone: "+919876543210",
        },
      },
    });
    expect(checkoutRes.ok()).toBe(true);

    // 3. Open /intelligence/care and verify purchased product + verified care
    await page.goto("/intelligence/care", { waitUntil: "networkidle" });
    await expect(
      page.getByRole("heading", { name: "Post-Purchase Care Specialist" })
    ).toBeVisible();
    await expect(page.getByTestId("care-purchases-list")).toContainText(
      "Fine Merino Crewneck"
    );
    await expect(page.getByTestId("care-verification-badge")).toContainText(
      "BRAND_VERIFIED"
    );

    // 4. Ask a product-specific care question
    await page
      .getByTestId("care-question-input")
      .fill("How should I wash and dry this knit?");
    await page.getByTestId("care-ask-button").click();
    await expect(page.getByTestId("care-ask-answer")).toBeVisible();
    await expect(page.getByTestId("care-history-list")).toContainText(
      "ASKED_QUESTION"
    );

    // 5. Grant CARE_REMINDERS consent and schedule, toggle, and delete a reminder
    await page.getByTestId("care-reminder-title").fill("Inspect merino storage");
    await page.getByTestId("care-reminder-consent").check();
    await page.getByTestId("care-reminder-submit").click();
    await expect(page.getByTestId("care-reminders-list")).toContainText(
      "Inspect merino storage"
    );

    await page.getByRole("button", { name: "Disable" }).first().click();
    await expect(page.getByTestId("care-reminders-list")).toContainText(
      "DISABLED"
    );

    await page.locator('[data-testid^="care-reminder-delete-"]').first().click();
    await expect(page.getByText("Care reminder deleted.")).toBeVisible();

    // 6. Verify mobile 390px layout has zero horizontal overflow
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/intelligence/care", { waitUntil: "networkidle" });
    await expect(
      page.getByRole("heading", { name: "Post-Purchase Care Specialist" })
    ).toBeVisible();
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 1
    );
    expect(overflow).toBe(false);
  });
});
