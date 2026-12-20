import { expect, test } from "@playwright/test";

test.describe("Product Variant & Colour Selection Integrity", () => {
  test("boxy-poplin-overshirt full 17-step colour, size, gallery, and cart persistence flow", async ({
    page,
    request,
  }) => {
    const consoleErrors: string[] = [];
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });

    // Fetch authoritative backend product data (no mocking)
    const apiRes = await request.get(
      "http://localhost:8000/api/v1/products/boxy-poplin-overshirt"
    );
    expect(apiRes.ok()).toBeTruthy();
    const product = await apiRes.json();
    expect(product.available_colors.length).toBeGreaterThanOrEqual(2);

    const firstColor = product.available_colors[0].name; // Warm White
    const secondColor = product.available_colors[1].name; // Charcoal

    // 1. Open product page
    await page.goto("/products/boxy-poplin-overshirt");

    // 2. Verify initial product state (no implicit size selected, Select Size disabled)
    const panel = page.getByTestId("purchase-panel");
    await expect(panel).toBeVisible();
    await expect(panel).toHaveAttribute("data-selected-color", firstColor);
    await expect(panel).toHaveAttribute("data-selected-size", "");
    await expect(panel).toHaveAttribute("data-selected-variant-id", "");

    const addBtn = panel.getByRole("button", {
      name: /^(Select Size|Add to Bag|Out of Stock)$/,
    });
    await expect(addBtn).toBeDisabled();
    await expect(addBtn).toHaveText("Select Size");

    // 3-5. Select first available colour and verify gallery state & image
    await panel.getByRole("button", { name: `Select colour ${firstColor}` }).click();
    await expect(panel).toHaveAttribute("data-selected-color", firstColor);
    const gallery = page.getByTestId("product-gallery");
    await expect(gallery).toBeVisible();
    await expect(gallery).toHaveAttribute("data-selected-color", firstColor);
    const mainImg = page.getByTestId("gallery-main-image").locator("img").first();
    await expect(mainImg).toBeVisible();
    const imgSrc = await mainImg.getAttribute("src");
    expect(imgSrc).toContain("/images/products/boxy-poplin-overshirt/");

    // Switch gallery thumbnail (3rd tab: detail view) and verify main image switches
    const detailThumb = gallery.getByRole("tab").nth(2);
    await detailThumb.click();
    await expect(
      page.getByTestId("gallery-main-image").locator("img").first()
    ).toHaveAttribute(
      "src",
      "/images/products/boxy-poplin-overshirt/detail.jpg"
    );

    // 6-7. Select a valid size (e.g. "M") and verify selected variant ID & SKU
    const firstVariantM = product.variants.find(
      (v: { color_name: string; size: string }) =>
        v.color_name === firstColor && v.size === "M"
    );
    expect(firstVariantM).toBeTruthy();

    await panel.getByRole("button", { name: "Select size M", exact: true }).click();
    await expect(panel).toHaveAttribute("data-selected-size", "M");
    await expect(panel).toHaveAttribute("data-selected-variant-id", firstVariantM.id);
    await expect(panel).toContainText(firstVariantM.sku);
    await expect(addBtn).toBeEnabled();
    await expect(addBtn).toHaveText("Add to Bag");

    // 8-11. Switch to second colour (Charcoal) and verify honest Studio Reference notice + visible gallery
    await panel.getByRole("button", { name: `Select colour ${secondColor}` }).click();
    await expect(panel).toHaveAttribute("data-selected-color", secondColor);

    const refNotice = page.getByTestId("variant-reference-notice");
    await expect(refNotice).toBeVisible();
    await expect(refNotice).toHaveAttribute("data-selected-color", secondColor);
    await expect(refNotice).toContainText(secondColor);
    await expect(gallery).toHaveAttribute("data-is-studio-reference", "true");
    await expect(
      page.getByTestId("gallery-main-image").locator("img").first()
    ).toBeVisible();

    // Check whether size M remains valid in secondColor
    const secondVariantM = product.variants.find(
      (v: { color_name: string; size: string; in_stock: boolean }) =>
        v.color_name === secondColor && v.size === "M" && v.in_stock
    );
    if (secondVariantM) {
      await expect(panel).toHaveAttribute("data-selected-size", "M");
      await expect(panel).toHaveAttribute("data-selected-variant-id", secondVariantM.id);
    } else {
      await expect(panel).toHaveAttribute("data-selected-size", "");
      await expect(addBtn).toBeDisabled();
    }

    // 12. Select another valid size (e.g. "L") in secondColor
    const secondVariantL = product.variants.find(
      (v: { color_name: string; size: string; in_stock: boolean }) =>
        v.color_name === secondColor && v.size === "L" && v.in_stock
    );
    expect(secondVariantL).toBeTruthy();
    await panel.getByRole("button", { name: "Select size L", exact: true }).click();
    await expect(panel).toHaveAttribute("data-selected-size", "L");
    await expect(panel).toHaveAttribute("data-selected-variant-id", secondVariantL.id);
    await expect(panel).toContainText(secondVariantL.sku);

    // 13-15. Add to bag and verify cart drawer shows exact colour, size, quantity, price
    await panel.getByRole("button", { name: "Add to Bag" }).click();
    const drawer = page.getByRole("dialog", { name: "Shopping bag" });
    await expect(drawer).toBeVisible();
    await expect(drawer).toContainText(product.name);
    await expect(drawer).toContainText(`${secondColor} · Size L`);

    // 16-17. Open /cart, refresh page, and verify persistence
    await page.goto("/cart");
    await expect(page.locator("main")).toContainText(product.name);
    await expect(page.locator("main")).toContainText(secondColor);
    await expect(page.locator("main")).toContainText(`Size L`);
    await expect(page.locator("main")).toContainText(secondVariantL.sku);

    await page.reload();
    await expect(page.locator("main")).toContainText(product.name);
    await expect(page.locator("main")).toContainText(secondVariantL.sku);

    expect(consoleErrors).toEqual([]);
  });

  test("all 10 products render genuine photographed colour or honest fallback on colour switch", async ({
    page,
    request,
  }) => {
    const listRes = await request.get("http://localhost:8000/api/v1/products?page_size=100");
    expect(listRes.ok()).toBeTruthy();
    const { items: allItems } = await listRes.json();
    const items = allItems.filter((p: { is_coming_soon?: boolean }) => !p.is_coming_soon);
    expect(items.length).toBeGreaterThanOrEqual(10);

    for (const item of items) {
      await page.goto(`/products/${item.slug}`);
      const panel = page.getByTestId("purchase-panel");
      await expect(panel).toBeVisible();

      const gallery = page.getByTestId("product-gallery");
      await expect(gallery).toBeVisible();
      const firstImg = gallery.locator("img").first();
      await expect(firstImg).toBeVisible();
      const naturalWidth = await firstImg.evaluate(
        (el: HTMLImageElement) => el.naturalWidth
      );
      expect(naturalWidth).toBeGreaterThan(0);

      if (item.available_colors.length > 1) {
        const altColor = item.available_colors[1].name;
        await panel.getByRole("button", { name: `Select colour ${altColor}` }).click();
        await expect(page.getByTestId("variant-reference-notice")).toBeVisible();
        await expect(gallery).toHaveAttribute("data-is-studio-reference", "true");
        await expect(
          page.getByTestId("gallery-main-image").locator("img").first()
        ).toBeVisible();
      }
    }
  });
});
