import { expect, test } from "@playwright/test";

test.describe("Milestone 18.5.3 — End-to-End Customer Validation & Garment-Aware Virtual Try-On", () => {
  test("full authenticated customer journey: drawer GLB preview, garment size switching, appearance separation, refresh & re-login persistence", async ({
    page,
  }) => {
    test.setTimeout(180_000);
    const email = `m1853-${Date.now()}@example.com`;
    const password = "StrongPassword123!";

    // 1. Register authenticated customer
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/account", { waitUntil: "networkidle" });
    await page.getByRole("button", { name: /Create Account/i }).click();
    await page.fill("#auth-first-name", "Journey");
    await page.fill("#auth-last-name", "Customer");
    await page.fill("#auth-email", email);
    await page.fill("#auth-password", password);
    await Promise.all([
      page.waitForResponse((r) => r.url().includes("/auth/register") && r.status() < 400),
      page.locator('form button[type="submit"]').click(),
    ]);
    await expect(page.getByTestId("account-tryon-link")).toBeVisible();

    // Mock getUserMedia denial to verify graceful camera permission handling
    await page.addInitScript(() => {
      if (navigator.mediaDevices) {
        navigator.mediaDevices.getUserMedia = async () => {
          throw new DOMException("Permission denied", "NotAllowedError");
        };
      }
    });

    // 2. Open approved in-stock Stand Collar Twill Shirt PDP -> open Find Your Fit
    await page.goto("/products/stand-collar-twill-shirt", { waitUntil: "networkidle" });
    await page.getByTestId("open-size-guide").click();
    const drawer = page.getByTestId("fit-guide-drawer");
    await expect(drawer).toBeVisible();
    await page.getByTestId("fit-tab-finder").click();

    // Authenticated user must NOT see a Sign In button
    await expect(drawer.getByRole("link", { name: /Sign In/i })).toHaveCount(0);

    // 3. Grant consents & verify camera denial fallback
    await Promise.all([
      page.waitForResponse((r) => r.url().includes("/account/consents") && r.status() < 400),
      page.getByTestId("grant-video-consent-btn").click(),
    ]);
    const videoPanel = page.getByTestId("guided-video-capture-panel");
    await videoPanel.getByRole("button", { name: /Open Live Camera Preview/i }).click();
    await expect(videoPanel).toContainText(/Camera permission unavailable/i);

    // 4. Upload Front, Left Side, Rear, Right Side views -> MHR reconstruction
    await videoPanel.getByRole("button", { name: "Photo Fallback" }).click();
    await page.getByTestId("upload-angle-FRONT").setInputFiles(
      "../experiments/digital-human-poc/output/gt_dataset/views/front.png"
    );
    await page.getByTestId("upload-angle-LEFT_SIDE").setInputFiles(
      "../experiments/digital-human-poc/output/gt_dataset/views/side_left.png"
    );
    await page.getByTestId("upload-angle-REAR").setInputFiles(
      "../experiments/digital-human-poc/output/gt_dataset/views/rear.png"
    );
    await page.getByTestId("upload-angle-RIGHT_SIDE").setInputFiles(
      "../experiments/digital-human-poc/output/gt_dataset/views/side_right.png"
    );

    await Promise.all([
      page.waitForResponse(
        (r) => r.url().includes("/intelligence/tryon/reconstruct-from-video") && r.status() < 400
      ),
      page.getByTestId("submit-video-capture-btn").click(),
    ]);

    // 5. Verify reconstructed GLB preview & measurement confidence inside drawer
    const drawerPreview = page.getByTestId("drawer-mhr-preview");
    await expect(drawerPreview).toBeVisible();
    await expect(drawerPreview.getByTestId("tryon-webgl-canvas")).toHaveAttribute(
      "data-mhr-glb-loaded",
      "true",
      { timeout: 15000 }
    );
    const confTable = page.getByTestId("measurement-confidence-table");
    await expect(confTable).toContainText("Awaiting Approval");

    await page.screenshot({
      path: "/Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/m1853_drawer_glb_preview.png",
    });

    // 6. Approve reconstruction & close drawer -> PDP FitRecommendationPanel recalculates
    await Promise.all([
      page.waitForResponse(
        (r) => r.url().includes("/intelligence/tryon/approve-reconstruction") && r.status() < 400
      ),
      page.getByTestId("approve-body-profile-btn").click(),
    ]);
    await expect(confTable).toContainText("Approved");
    await page.getByTestId("fit-drawer-close").click();
    await Promise.all([
      page.waitForResponse((r) => r.url().includes("/intelligence/fit/recommend") && r.status() < 400),
      page.getByTestId("pdp-find-my-size").click(),
    ]);

    // 7. Navigate to 3D Try-On with Stand Collar Twill Shirt -> verify MHR + Shirt GLBs & size switching
    await page.goto("/intelligence/tryon?product=stand-collar-twill-shirt", { waitUntil: "networkidle" });
    const canvas = page.getByTestId("tryon-webgl-canvas");
    await expect(canvas).toHaveAttribute("data-mhr-glb-loaded", "true", { timeout: 15000 });
    await expect(canvas).toHaveAttribute("data-garment-glb-loaded", "true", { timeout: 15000 });
    await expect(page.getByTestId("garment-glb-badge")).toContainText("Garment Asset");

    // Switch size to XL and verify new size-specific garment GLB loads
    await Promise.all([
      page.waitForResponse(
        (r) => r.url().includes("/intelligence/tryon/garment.glb") && r.url().includes("size=XL") && r.status() < 400
      ),
      page.getByTestId("tryon-size-XL").click(),
    ]);
    await expect(canvas).toHaveAttribute("data-garment-size", "XL");
    await expect(canvas).toHaveAttribute("data-garment-glb-loaded", "true", { timeout: 15000 });

    // Front / Side / Rear / 360 controls
    await page.getByTestId("tryon-view-side").click();
    await expect(canvas).toHaveAttribute("data-view-preset", "side");
    await page.getByTestId("tryon-view-rear").click();
    await expect(canvas).toHaveAttribute("data-view-preset", "rear");
    await page.getByRole("button", { name: "Front", exact: true }).click();

    // Update appearance independently
    const appPanel = page.getByTestId("appearance-studio-panel");
    await appPanel.getByRole("button", { name: "Warm Tan" }).click();
    await Promise.all([
      page.waitForResponse((r) => r.url().includes("/intelligence/tryon/appearance") && r.status() < 400),
      page.getByTestId("confirm-appearance-btn").click(),
    ]);
    await page.waitForTimeout(500);
    await page.screenshot({
      path: "/Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/m1853_tryon_shirt_xl.png",
    });

    // 8. Verify persistence across page refresh
    await page.reload({ waitUntil: "networkidle" });
    await expect(canvas).toHaveAttribute("data-mhr-glb-loaded", "true", { timeout: 15000 });
    await expect(appPanel).toContainText("Customer Confirmed");

    // 9. Verify persistence across logout + new login session
    await page.goto("/account", { waitUntil: "networkidle" });
    await page.getByRole("button", { name: /Sign Out/i }).click();
    await expect(page.locator("#auth-email")).toBeVisible({ timeout: 10000 });
    await page.fill("#auth-email", email);
    await page.fill("#auth-password", password);
    await Promise.all([
      page.waitForResponse((r) => r.url().includes("/auth/login") && r.status() < 400),
      page.locator('form button[type="submit"]').click(),
    ]);
    await page.goto("/intelligence/tryon?product=stand-collar-twill-shirt", { waitUntil: "networkidle" });
    await expect(page.getByTestId("tryon-webgl-canvas")).toHaveAttribute(
      "data-mhr-glb-loaded",
      "true",
      { timeout: 15000 }
    );
  });
});
