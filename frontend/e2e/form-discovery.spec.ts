import { expect, test } from "@playwright/test";

test.describe("Milestone 8A — AUREN Form Discovery", () => {
  test("navigates to /form, distinguishes Customised Essentials and Atelier Bespoke, and preserves RTW", async ({
    page,
  }) => {
    await page.goto("/");
    await page.getByRole("link", { name: "Form", exact: true }).first().click();
    await expect(page).toHaveURL(/\/form$/);

    await expect(
      page.getByRole("heading", { name: /Tailored to\s*Your Exact\s*Proportion\./i })
    ).toBeVisible();
    await expect(
      page.getByRole("heading", { name: "Customised Essentials" })
    ).toBeVisible();
    await expect(
      page.getByRole("heading", { name: "Atelier Bespoke" })
    ).toBeVisible();
    await expect(
      page.getByRole("heading", { name: "Available Form Pieces" })
    ).toBeVisible();

    // Zero horizontal overflow at 1440px and 390px
    for (const vp of [
      { width: 1440, height: 900 },
      { width: 390, height: 844 },
    ]) {
      await page.setViewportSize(vp);
      const overflow = await page.evaluate(
        () =>
          document.documentElement.scrollWidth >
          document.documentElement.clientWidth
      );
      expect(overflow).toBe(false);
    }
  });
});
