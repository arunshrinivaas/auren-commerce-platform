import { expect, test } from "@playwright/test";

const CHECKS: Array<{ slug: string; color: string; expectedSrc: string }> = [
  {
    slug: "boxy-poplin-overshirt",
    color: "Charcoal",
    expectedSrc: "/images/products/boxy-poplin-overshirt/charcoal-front.jpg",
  },
  {
    slug: "fine-merino-crewneck",
    color: "Oxblood",
    expectedSrc: "/images/products/fine-merino-crewneck/oxblood-front.jpg",
  },
  {
    slug: "fine-merino-crewneck",
    color: "Stone",
    expectedSrc: "/images/products/fine-merino-crewneck/stone-front.jpg",
  },
  {
    slug: "unlined-architectural-mac",
    color: "Black",
    expectedSrc: "/images/products/unlined-architectural-mac/black-front.jpg",
  },
  {
    slug: "cropped-wool-blouson",
    color: "Oxblood",
    expectedSrc: "/images/products/cropped-wool-blouson/oxblood-front.jpg",
  },
];

test.describe("Milestone 17.2 Phase 2 Batch 1 — RTW Colourway Photography", () => {
  test("selecting secondary colourways updates PDP gallery to genuine colourway photo", async ({
    page,
  }) => {
    for (const vp of [
      { width: 1440, height: 900 },
      { width: 390, height: 844 },
    ]) {
      await page.setViewportSize(vp);
      for (const item of CHECKS) {
        await page.goto(`/products/${item.slug}`);
        await page
          .getByRole("button", {
            name: new RegExp(`Select colour ${item.color}`, "i"),
          })
          .click();
        const mainImg = page.locator(`img[src*="${item.expectedSrc}"]`).first();
        await expect(mainImg).toBeVisible();
        await expect
          .poll(async () =>
            mainImg.evaluate(
              (img: HTMLImageElement) => img.complete && img.naturalWidth > 0
            )
          )
          .toBe(true);
      }
    }
  });
});
