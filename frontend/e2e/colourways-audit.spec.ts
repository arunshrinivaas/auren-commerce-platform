import { expect, test } from "@playwright/test";

const PRODUCTS_AND_COLOURS: Array<{
  slug: string;
  photographed: string;
  colours: string[];
}> = [
  { slug: "boxy-poplin-overshirt", photographed: "Warm White", colours: ["Warm White", "Charcoal"] },
  { slug: "cropped-drawstring-trouser", photographed: "Black", colours: ["Black", "Muted Grey"] },
  { slug: "cropped-wool-blouson", photographed: "Charcoal", colours: ["Charcoal", "Oxblood"] },
  { slug: "double-pleated-wool-trouser", photographed: "Charcoal", colours: ["Charcoal", "Stone"] },
  { slug: "fine-merino-crewneck", photographed: "Charcoal", colours: ["Charcoal", "Oxblood", "Stone"] },
  { slug: "heavyweight-jersey-tee", photographed: "Warm White", colours: ["Warm White", "Charcoal", "Oxblood"] },
  { slug: "minimal-leather-belt", photographed: "Black", colours: ["Black", "Charcoal"] },
  { slug: "selvedge-straight-denim", photographed: "Black", colours: ["Black", "Charcoal"] },
  { slug: "stand-collar-twill-shirt", photographed: "Stone", colours: ["Stone", "Black"] },
  { slug: "unlined-architectural-mac", photographed: "Stone", colours: ["Stone", "Black"] },
];

test.describe("All 10 Products & 22 Colourways Verification", () => {
  for (const item of PRODUCTS_AND_COLOURS) {
    test(`verifies all colourways on /products/${item.slug}`, async ({ page }) => {
      await page.goto(`/products/${item.slug}`);
      const gallery = page.getByTestId("product-gallery");
      await expect(gallery).toBeVisible();

      for (const colour of item.colours) {
        await page.getByRole("button", { name: `Select colour ${colour}` }).click();
        await expect(gallery).toHaveAttribute("data-selected-color", colour);

        if (colour === item.photographed) {
          await expect(gallery).toHaveAttribute("data-is-studio-reference", "false");
          await expect(page.getByTestId("variant-reference-notice")).not.toBeVisible();
        } else {
          await expect(gallery).toHaveAttribute("data-is-studio-reference", "true");
          await expect(page.getByTestId("variant-reference-notice")).toBeVisible();
        }
      }
    });
  }
});
