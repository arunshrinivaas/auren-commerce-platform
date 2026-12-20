import { expect, test } from "@playwright/test";

test.describe("Milestone 13.4 — Fit Intelligence & Custom Fit", () => {
  test("renders fit profile status, computes recommendation, checks eligibility, and passes mobile 390px overflow", async ({
    page,
  }) => {
    const uniqueEmail = `fit-e2e-${Date.now()}@example.com`;
    await page.setViewportSize({ width: 1440, height: 900 });

    // 1. Register customer
    await page.goto("/account", { waitUntil: "networkidle" });
    await page.getByRole("button", { name: "Create Account" }).click();
    await page.getByLabel("First Name").fill("Fit");
    await page.getByLabel("Last Name").fill("Client");
    await page.getByLabel("Email").fill(uniqueEmail);
    await page.getByLabel("Password").fill("StrongPassword123!");
    await page.getByRole("button", { name: "Create Account" }).last().click();
    await expect(page.getByText(uniqueEmail)).toBeVisible();

    // 2. Visit /intelligence/fit
    await page.goto("/intelligence/fit", { waitUntil: "networkidle" });
    await expect(
      page.getByRole("heading", { name: /Fit Intelligence/i })
    ).toBeVisible();
    await expect(
      page.getByText("Encrypted Measurement Profile", { exact: true })
    ).toBeVisible();

    // 3. Request fit recommendation for first garment
    await page.getByRole("button", { name: "RELAXED" }).click();
    await page.getByRole("button", { name: "Get Fit Recommendation" }).click();
    await expect(page.getByText("Recommended Size")).toBeVisible();
    await expect(
      page.getByText("Premium Custom Fit Eligibility")
    ).toBeVisible();

    // 4. Verify mobile 390px layout has zero horizontal overflow
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/intelligence/fit", { waitUntil: "networkidle" });
    await expect(
      page.getByRole("heading", { name: /Fit Intelligence/i })
    ).toBeVisible();
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 1
    );
    expect(overflow).toBe(false);
  });
});
