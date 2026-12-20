import { expect, test } from "@playwright/test";

test.describe("Storefront End-to-End Customer Journeys", () => {
  test("homepage -> product -> filtering/sorting -> cart -> register -> checkout -> order history", async ({
    page,
  }) => {
    const uniqueEmail = `e2e.${Date.now()}@example.com`;

    // 1. Homepage -> click New Arrivals link
    await page.goto("/");
    await expect(page.getByRole("heading", { name: /Form\.\s*Function\.\s*Identity\./i })).toBeVisible();
    await page.getByRole("link", { name: "New Arrivals" }).first().click();
    await expect(page).toHaveURL(/\/new-arrivals/);

    // 2. Shop filtering & sorting
    await page.goto("/shop");
    await page.getByLabel("Filter by category").selectOption("shirts");
    await expect(page).toHaveURL(/category=shirts/);
    await page.getByLabel("Sort products").selectOption("price_asc");
    await expect(page).toHaveURL(/sort=price_asc/);
    await expect(page.locator("main")).toContainText("Boxy Poplin Overshirt");

    // Reset filters
    await page.getByRole("button", { name: "Clear" }).click();
    await expect(page).toHaveURL(/\/shop$/);

    // 3. Product selection & cart quantity update + removal
    await page.goto("/products/heavyweight-jersey-tee");
    const panel = page.getByTestId("purchase-panel");
    await panel.getByRole("button", { name: "Select size M", exact: true }).click();
    await panel.getByRole("button", { name: "Add to Bag" }).click();

    const drawer = page.getByRole("dialog", { name: "Shopping bag" });
    await expect(drawer).toBeVisible();
    await drawer.getByRole("link", { name: "View Bag" }).click();
    await expect(page).toHaveURL(/\/cart/);

    // Increment quantity on /cart, then test removal and re-add
    await page.getByRole("button", { name: "Increase quantity" }).first().click();
    await expect(page.locator("main")).toContainText("2");
    await page.getByRole("button", { name: /Remove/i }).first().click();
    await expect(page.locator("main")).toContainText(/empty/i);

    // Re-add item for checkout
    await page.goto("/products/heavyweight-jersey-tee");
    await page.getByTestId("purchase-panel").getByRole("button", { name: "Select size M", exact: true }).click();
    await page.getByTestId("purchase-panel").getByRole("button", { name: "Add to Bag" }).click();
    await expect(page.getByRole("dialog", { name: "Shopping bag" })).toBeVisible();

    // 4. Register a fresh isolated customer
    await page.goto("/account");
    await page.getByRole("button", { name: "Create Account" }).first().click();
    await page.getByLabel("First Name").fill("Arjun");
    await page.getByLabel("Last Name").fill("Mehta");
    await page.getByLabel("Email").fill(uniqueEmail);
    await page.getByLabel("Password").fill("AurenTestPass123!");
    await page.locator("form").getByRole("button", { name: "Create Account" }).click();

    await expect(page.locator("main")).toContainText(uniqueEmail);
    await expect(page.getByLabel("First Name")).toHaveValue("Arjun");
    await expect(page.getByLabel("Last Name")).toHaveValue("Mehta");

    // 5. Guest cart merged into authenticated customer -> Checkout
    await page.goto("/checkout");
    await expect(page.locator("main")).toContainText("Heavyweight Jersey Tee");
    await page.getByLabel(/Full Name/i).fill("Arjun Mehta");
    await page.getByLabel(/Address Line 1/i).fill("14 Lavelle Road");
    await page.getByLabel(/City/i).fill("Bengaluru");
    await page.getByLabel(/State/i).fill("Karnataka");
    await page.getByLabel(/PIN Code/i).fill("560001");
    await page.getByRole("button", { name: "Place Simulated Order" }).click();

    // 6. Order confirmation
    await expect(page).toHaveURL(/\/orders\/AUR-/);
    await expect(page.locator("main")).toContainText("Heavyweight Jersey Tee");
    const orderUrl = page.url();
    const orderNumber = orderUrl.split("/orders/")[1];

    // 7. Account order history shows the new order
    await page.goto("/account");
    await expect(page.locator("main")).toContainText(orderNumber);
  });
});
