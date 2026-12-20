import { expect, test } from "@playwright/test";

test.describe("Milestone 14.2 — Unified AUREN Assistant", () => {
  test("opens context-aware drawer from PDP, routes fit and discovery, and passes mobile 390px overflow", async ({
    page,
  }) => {
    const uniqueEmail = `assist-e2e-${Date.now()}@example.com`;
    await page.setViewportSize({ width: 1440, height: 900 });

    // 1. Register customer
    await page.goto("/account", { waitUntil: "networkidle" });
    await page.getByRole("button", { name: "Create Account" }).click();
    await page.getByLabel("First Name").fill("Assist");
    await page.getByLabel("Last Name").fill("Client");
    await page.getByLabel("Email").fill(uniqueEmail);
    await page.getByLabel("Password").fill("StrongPassword123!");
    await page.getByRole("button", { name: "Create Account" }).last().click();
    await expect(page.getByText(uniqueEmail)).toBeVisible();

    // 2. Open PDP and launch AUREN Assistant contextually
    await page.goto("/products/fine-merino-crewneck", {
      waitUntil: "networkidle",
    });
    await page.getByTestId("pdp-ask-assistant-btn").click();
    await expect(page.getByTestId("auren-assistant-drawer")).toBeVisible();
    await expect(page.getByTestId("auren-assistant-drawer")).toContainText("PDP");

    // 3. Ask Fit question
    await page
      .getByTestId("auren-assistant-input")
      .fill("Which size should I buy?");
    await page.getByTestId("auren-assistant-send").click();
    await expect(page.getByTestId("auren-assistant-drawer")).toContainText(
      "Fit guidance for Fine Merino Crewneck"
    );

    // 4. Ask Discovery / Styling question
    await page
      .getByTestId("auren-assistant-input")
      .fill("Find me something suitable for a dinner.");
    await page.getByTestId("auren-assistant-send").click();
    await expect(page.getByTestId("auren-assistant-drawer")).toContainText(
      "Styling suggestion"
    );

    // 5. Mobile 390px zero-overflow check
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/shop", { waitUntil: "networkidle" });
    await page.getByTestId("auren-assistant-trigger").click();
    await expect(page.getByTestId("auren-assistant-drawer")).toBeVisible();
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 1
    );
    expect(overflow).toBe(false);
  });
});
