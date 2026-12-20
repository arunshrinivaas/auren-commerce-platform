import { expect, test } from "@playwright/test";

test.describe("Milestone 14.3 — Personalisation Engine", () => {
  test("manages consents and explicit preferences, renders tailored shop recommendations, resets profile, and checks mobile 390px", async ({
    page,
  }) => {
    const uniqueEmail = `pers-e2e-${Date.now()}@example.com`;
    await page.setViewportSize({ width: 1440, height: 900 });

    // 1. Register customer
    await page.goto("/account", { waitUntil: "networkidle" });
    await page.getByRole("button", { name: "Create Account" }).click();
    await page.getByLabel("First Name").fill("Pers");
    await page.getByLabel("Last Name").fill("Client");
    await page.getByLabel("Email").fill(uniqueEmail);
    await page.getByLabel("Password").fill("StrongPassword123!");
    await page.getByRole("button", { name: "Create Account" }).last().click();
    await expect(page.getByText(uniqueEmail)).toBeVisible();

    // 2. Open /account/preferences
    await page.getByTestId("account-preferences-link").click();
    await expect(page).toHaveURL(/\/account\/preferences$/);

    // 3. Grant consents and save explicit preferences
    await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes("/personalisation/consent") && res.status() < 400
      ),
      page.getByTestId("consent-personalisation").click(),
    ]);
    await expect(page.getByText("Privacy consent updated.")).toBeVisible();
    await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes("/personalisation/consent") && res.status() < 400
      ),
      page.getByTestId("consent-behavioural").click(),
    ]);
    await page.getByTestId("pref-categories-input").fill("knitwear");
    await page.getByTestId("pref-colors-input").fill("Charcoal");
    await page.getByTestId("pref-budget-input").fill("15000");
    await page.getByTestId("save-preferences-btn").click();
    await expect(page.getByText("Style preferences saved.")).toBeVisible();

    const profCheck = await page.request.get("/api/commerce/personalisation/preferences");
    expect(profCheck.ok()).toBe(true);
    const profJson = await profCheck.json();
    expect(profJson.personalisation_consent).toBe(true);
    expect(profJson.preferred_categories).toContain("knitwear");

    // 4. Verify tailored recommendations on /shop
    await page.goto("/shop?department=clothing", { waitUntil: "networkidle" });
    await expect(
      page.getByTestId("stylist-recommendation-section")
    ).toContainText("Tailored Selection");

    // 5. Reset profile on /account/preferences and check mobile 390px
    await page.goto("/account/preferences", { waitUntil: "networkidle" });
    await page.getByTestId("reset-personalisation-btn").click();
    await expect(
      page.getByText("Preferences reset and behavioural interaction history deleted.")
    ).toBeVisible();

    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/account/preferences", { waitUntil: "networkidle" });
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 1
    );
    expect(overflow).toBe(false);
  });
});
