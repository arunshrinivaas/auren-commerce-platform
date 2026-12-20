import { expect, test } from "@playwright/test";

test.describe("Milestone 14.5 — Autonomous Commerce Workflows", () => {
  test("plans, approves, and executes a shopping list workflow from /account, and passes mobile 390px overflow", async ({
    page,
  }) => {
    const uniqueEmail = `wf-e2e-${Date.now()}@example.com`;
    await page.setViewportSize({ width: 1440, height: 900 });

    // 1. Register customer on /account
    await page.goto("/account", { waitUntil: "networkidle" });
    await page.getByRole("button", { name: "Create Account" }).click();
    await page.getByLabel("First Name").fill("Workflow");
    await page.getByLabel("Last Name").fill("Client");
    await page.getByLabel("Email").fill(uniqueEmail);
    await page.getByLabel("Password").fill("StrongPassword123!");
    await page.getByRole("button", { name: "Create Account" }).last().click();
    await expect(page.getByText(uniqueEmail)).toBeVisible();

    // 2. Plan a SHOPPING_LIST workflow
    await expect(page.getByTestId("account-workflows-panel")).toBeVisible();
    await page
      .getByTestId("workflow-goal-input")
      .fill("Smart casual weekend shopping list");
    await page.getByTestId("workflow-plan-btn").click();
    await expect(page.getByTestId("workflow-list")).toContainText(
      "AWAITING_APPROVAL"
    );

    // 3. Approve & Execute
    await page.locator('[data-testid^="workflow-approve-"]').first().click();
    await expect(page.getByTestId("workflow-list")).toContainText("COMPLETED");

    // 4. Mobile 390px zero-overflow check
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/account", { waitUntil: "networkidle" });
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 1
    );
    expect(overflow).toBe(false);
  });
});
