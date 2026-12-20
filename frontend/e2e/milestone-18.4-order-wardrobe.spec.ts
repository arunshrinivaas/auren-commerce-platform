import { expect, test } from "@playwright/test";

test.describe("Milestone 18.4 — Order-to-Wardrobe Lifecycle", () => {
  test("authenticated order progresses to delivered and customer confirms ownership in Digital Wardrobe", async ({
    page,
  }) => {
    const email = `m184-${Date.now()}@example.com`;
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/account");

    // 1. Register customer
    await page.getByRole("button", { name: /Create Account/i }).click();
    await page.fill("#auth-first-name", "Order");
    await page.fill("#auth-last-name", "Wardrobe");
    await page.fill("#auth-email", email);
    await page.fill("#auth-password", "StrongPassword123!");
    await Promise.all([
      page.waitForResponse(
        (res) => res.url().includes("/auth/register") && res.status() < 400
      ),
      page.locator('form button[type="submit"]').click(),
    ]);
    await expect(page.getByTestId("account-tryon-link")).toBeVisible();

    // 2. Add Boxy Poplin Overshirt to bag
    await page.goto("/products/boxy-poplin-overshirt");
    await page
      .locator('button[aria-label^="Select size "]:not([disabled])')
      .first()
      .click();
    await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes("/cart") &&
          res.request().method() === "POST" &&
          res.status() < 400
      ),
      page.getByRole("button", { name: /Add to Bag/i }).click(),
    ]);

    // 3. Checkout
    await page.goto("/checkout");
    await page.fill("#checkout-email", email);
    await page.getByLabel(/Full Name/i).fill("Order Wardrobe");
    await page.getByLabel(/Address Line 1/i).fill("14 Lavelle Road");
    await page.getByLabel(/City/i).fill("Bengaluru");
    await page.getByLabel(/State/i).fill("Karnataka");
    await page.getByLabel(/Pin Code/i).fill("560001");
    const [orderRes] = await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes("/checkout") &&
          res.request().method() === "POST" &&
          res.status() === 201
      ),
      page.getByRole("button", { name: /Complete Order/i }).click(),
    ]);
    const orderData = await orderRes.json();
    const orderNumber = orderData.order_number;
    const orderItemId = orderData.items[0].id;

    await expect(page).toHaveURL(new RegExp(`/orders/${orderNumber}`));
    await expect(
      page.getByTestId(`order-item-wardrobe-${orderItemId}`)
    ).toContainText("Add to Wardrobe unlocks upon delivery");

    // 4. Transition order item to DELIVERED via API, reload, and confirm ownership
    const fulfilStatus = await page.evaluate(
      async ({ ordNum, itemId }) => {
        const r = await fetch(
          `/api/commerce/orders/${encodeURIComponent(ordNum)}/fulfilment`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              fulfilment_status: "DELIVERED",
              order_item_id: itemId,
            }),
          }
        );
        return r.status;
      },
      { ordNum: orderNumber, itemId: orderItemId }
    );
    expect(fulfilStatus).toBe(200);

    await page.reload({ waitUntil: "networkidle" });
    const addToWardrobeBtn = page.getByTestId(`add-to-wardrobe-${orderItemId}`);
    await expect(addToWardrobeBtn).toBeVisible();
    await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes("/intelligence/wardrobe/from-order-item") &&
          res.status() < 400
      ),
      addToWardrobeBtn.click(),
    ]);
    await expect(
      page.getByTestId(`order-item-wardrobe-${orderItemId}`)
    ).toContainText("Added to Digital Wardrobe");

    // 5. Verify item appears in Digital Wardrobe on desktop & mobile
    await page.goto("/intelligence/wardrobe", { waitUntil: "networkidle" });
    await expect(page.getByText("Boxy Poplin Overshirt").first()).toBeVisible();

    await page.setViewportSize({ width: 390, height: 844 });
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth
    );
    expect(overflow).toBe(false);
  });
});
