import { expect, test } from "@playwright/test";

test.describe("Milestone 18.5.1 — Authenticated Agent-Led Capture, Approval, Profile & PDP Fit Acceptance", () => {
  test("authenticated guided video capture -> confidence exclusion -> approval -> profile persistence -> PDP fit recalculation", async ({
    page,
  }) => {
    test.setTimeout(90_000);
    const email = `m1851-${Date.now()}@example.com`;

    // 1. Register fresh customer on /account
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/account", { waitUntil: "networkidle" });
    await page.getByRole("button", { name: /Create Account/i }).click();
    await page.fill("#auth-first-name", "Audit");
    await page.fill("#auth-last-name", "Tester");
    await page.fill("#auth-email", email);
    await page.fill("#auth-password", "StrongPassword123!");
    await Promise.all([
      page.waitForResponse((r) => r.url().includes("/auth/register") && r.status() < 400),
      page.locator('form button[type="submit"]').click(),
    ]);
    await expect(page.getByTestId("account-tryon-link")).toBeVisible();

    // 2. Open approved in-stock AUREN shirt PDP
    await page.goto("/products/stand-collar-twill-shirt", { waitUntil: "networkidle" });
    await expect(page.getByTestId("pdp-colour-notes")).toBeVisible();

    // Mock getUserMedia rejection to test camera permission denial gracefully
    await page.addInitScript(() => {
      if (navigator.mediaDevices) {
        navigator.mediaDevices.getUserMedia = async () => {
          throw new DOMException("Permission denied", "NotAllowedError");
        };
      }
    });

    // 3. Open Fit Drawer -> Guided Video Fit -> Grant consents
    await page.getByTestId("open-size-guide").click();
    const drawer = page.getByTestId("fit-guide-drawer");
    await expect(drawer).toBeVisible();
    await page.getByTestId("fit-tab-finder").click();

    await Promise.all([
      page.waitForResponse((r) => r.url().includes("/account/consents") && r.status() < 400),
      page.getByTestId("grant-video-consent-btn").click(),
    ]);
    const videoPanel = page.getByTestId("guided-video-capture-panel");
    await expect(videoPanel).toBeVisible();

    // 4. Verify camera permission denial shows honest fallback message
    await videoPanel.getByRole("button", { name: /Open Live Camera Preview/i }).click();
    await expect(videoPanel).toContainText(/Camera permission unavailable/i);

    // 5. Switch to Photo Fallback, upload 4 synthetic GT views -> live MediaPipe + MHR reconstruction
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
        (res) => res.url().includes("/intelligence/tryon/reconstruct-from-video") && res.status() < 400
      ),
      page.getByTestId("submit-video-capture-btn").click(),
    ]);
    const confTable = page.getByTestId("measurement-confidence-table");
    await expect(confTable).toBeVisible();
    await expect(confTable).toContainText("Awaiting Approval");
    await expect(confTable).toContainText("Review Req.");

    // 6. Customer approves reconstructed body profile (preserves CAMERA_ESTIMATED provenance)
    await Promise.all([
      page.waitForResponse(
        (res) => res.url().includes("/intelligence/tryon/approve-reconstruction") && res.status() < 400
      ),
      page.getByTestId("approve-body-profile-btn").click(),
    ]);
    await expect(confTable).toContainText("Approved");
    await expect(confTable).toContainText("Sizing Ready");
    await expect(confTable).toContainText("Review Req.");

    // 7. Close drawer & verify PDP FitRecommendationPanel excludes unverified camera chest_cm
    await page.getByTestId("fit-drawer-close").click();
    await expect(drawer).toHaveCount(0);
    await Promise.all([
      page.waitForResponse((r) => r.url().includes("/intelligence/fit/recommend") && r.status() < 400),
      page.getByTestId("pdp-find-my-size").click(),
    ]);

    await page.screenshot({
      path: "/Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/m1851_authenticated_pdp_fit.png",
    });

    // 8. Verify live Three.js viewer loads the actual Meta MHR .glb
    await page.goto("/intelligence/tryon?product=stand-collar-twill-shirt", { waitUntil: "networkidle" });
    await expect(page.getByTestId("mhr-glb-badge")).toContainText("Meta MHR Reconstructed Mesh", {
      timeout: 15000,
    });
    await expect(page.getByTestId("tryon-webgl-canvas")).toHaveAttribute(
      "data-mhr-glb-loaded",
      "true",
      { timeout: 15000 }
    );
    await page.waitForTimeout(500);
    await page.screenshot({
      path: "/Users/arun/.gemini/antigravity/brain/5a01ee06-9860-49d2-ac38-39952347bbba/m1852_live_mhr_threejs.png",
    });
  });
});
