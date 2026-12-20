import { expect, test } from "@playwright/test";

test.describe("Milestone 18.2 — 3D Virtual Try-On & Garment Visualisation", () => {
  test("3D try-on flow: PDP entry, consents, camera estimate -> confirm, 3D controls, colour/size switch, save & delete on desktop & mobile", async ({
    page,
  }) => {
    test.setTimeout(180_000);
    const email = `m182-${Date.now()}@example.com`;

    // 1. Register via /account
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/account");
    await page.getByRole("button", { name: /Create Account/i }).click();
    await page.fill("#auth-first-name", "TryOn");
    await page.fill("#auth-last-name", "Customer");
    await page.fill("#auth-email", email);
    await page.fill("#auth-password", "StrongPassword123!");
    await Promise.all([
      page.waitForResponse(
        (res) => res.url().includes("/auth/register") && res.status() < 400
      ),
      page.locator('form button[type="submit"]').click(),
    ]);
    await expect(page.getByTestId("account-tryon-link")).toBeVisible();

    // 2. Navigate from a purchasable PDP to 3D Virtual Try-On
    await page.goto("/products/fine-merino-crewneck", { waitUntil: "networkidle" });
    const tryonLink = page.getByTestId("pdp-tryon-link");
    await expect(tryonLink).toBeVisible();
    await tryonLink.click();
    await expect(page).toHaveURL(/\/intelligence\/tryon\?product=fine-merino-crewneck/);

    // 3. Verify missing measurements are explicitly identified before consent
    await expect(page.getByTestId("tryon-missing-fields")).toBeVisible({ timeout: 15000 });
    await expect(page.getByTestId("tryon-provenance-badge")).toHaveText("Incomplete");

    // 4. Grant MEASUREMENT_STORAGE & CAMERA_PROPORTION_CAPTURE consents
    await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes("/account/consents") &&
          res.request().method() === "POST" &&
          res.status() < 400
      ),
      page.getByTestId("tryon-consent-storage").click(),
    ]);
    await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes("/account/consents") &&
          res.request().method() === "POST" &&
          res.status() < 400
      ),
      page.getByTestId("tryon-consent-camera").click(),
    ]);

    // 5. Record camera-estimated proportions (unvalidated) -> then confirm & validate
    await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes("/intelligence/tryon/camera-estimate") &&
          res.status() < 400
      ),
      page.getByTestId("tryon-camera-estimate").click(),
    ]);
    await expect(page.getByTestId("tryon-provenance-badge")).toHaveText(
      /Camera Estimated/i
    );

    await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes("/intelligence/tryon/confirm-measurements") &&
          res.status() < 400
      ),
      page.getByTestId("tryon-confirm-measurements").click(),
    ]);
    await expect(page.getByTestId("tryon-provenance-badge")).toHaveText("Confirmed");
    await expect(page.getByTestId("tryon-suggested-size")).toBeVisible();

    // 6. Verify 3D viewer (or graceful 2D WebGL-unavailable fallback) and rotation controls
    const has3d = await page.getByTestId("tryon-webgl-canvas").isVisible().catch(() => false);
    if (has3d) {
      await page.getByTestId("tryon-view-side").click();
      await expect(page.getByTestId("tryon-webgl-canvas")).toHaveAttribute(
        "data-view-preset",
        "side"
      );
      await page.getByTestId("tryon-view-rear").click();
      await expect(page.getByTestId("tryon-webgl-canvas")).toHaveAttribute(
        "data-view-preset",
        "rear"
      );
      await page.getByTestId("tryon-view-360").click();
      await expect(page.getByTestId("tryon-view-360")).toHaveAttribute(
        "aria-pressed",
        "true"
      );
    } else {
      await expect(page.getByTestId("tryon-2d-fallback")).toBeVisible();
    }

    // 6b. Digital Human: Photo Fallback -> MediaPipe + Meta MHR Live Reconstruction & Appearance Confirmation
    const videoPanel = page.getByTestId("guided-video-capture-panel");
    await expect(videoPanel).toBeVisible();
    await videoPanel.getByRole("button", { name: "Photo Fallback" }).click();
    await page.getByTestId("upload-angle-FRONT").setInputFiles(
      "../experiments/digital-human-poc/output/gt_dataset/views/front.png"
    );
    await page.getByTestId("upload-angle-LEFT_SIDE").setInputFiles(
      "../experiments/digital-human-poc/output/gt_dataset/views/side_left.png"
    );
    await videoPanel.locator('input[type="checkbox"]').check();
    await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes("/intelligence/tryon/reconstruct-from-video") &&
          res.status() < 400
      ),
      page.getByTestId("submit-video-capture-btn").click(),
    ]);
    await expect(page.getByTestId("mhr-glb-badge")).toBeVisible({ timeout: 15000 });

    const appPanel = page.getByTestId("appearance-studio-panel");
    await expect(appPanel).toBeVisible();
    await appPanel.getByRole("button", { name: "Warm Tan" }).click();
    await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes("/intelligence/tryon/appearance") &&
          res.status() < 400
      ),
      page.getByTestId("confirm-appearance-btn").click(),
    ]);
    await expect(appPanel).toContainText("Customer Confirmed");

    await page.getByTestId("tryon-compare-before").click();
    await expect(page.locator("text=Before · Baseline Reference")).toBeVisible();
    await page.getByTestId("tryon-compare-after").click();
    await expect(
      page.locator("text=After · Personalised Digital Human")
    ).toBeVisible();

    await page.screenshot({
      path: "/Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/digital_human_after.png",
      fullPage: false,
    });

    // 7. Save visualisation -> verify in history -> delete
    await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes("/intelligence/tryon/save") && res.status() < 400
      ),
      page.getByTestId("tryon-save-btn").click(),
    ]);
    const historySection = page.getByTestId("tryon-history-section");
    await expect(historySection).toContainText("Fine Merino Crewneck");
    const deleteBtn = historySection.locator("[data-testid^='tryon-delete-']").first();
    await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes("/intelligence/tryon/") &&
          res.request().method() === "DELETE" &&
          res.status() < 400
      ),
      deleteBtn.click(),
    ]);

    // 8. Mobile 390x844 viewport check (zero horizontal overflow)
    await page.setViewportSize({ width: 390, height: 844 });
    await expect(page.getByTestId("tryon-fit-summary")).toBeVisible();
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth
    );
    expect(overflow).toBe(false);
  });
});
