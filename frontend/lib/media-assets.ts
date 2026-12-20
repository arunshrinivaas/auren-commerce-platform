import type { ProductImage } from "@/types/commerce";

export interface MappedGalleryImage extends ProductImage {
  view_label: string;
}

export interface ProductColorGalleryResult {
  images: MappedGalleryImage[];
  referenceImages: MappedGalleryImage[];
  isColorMatched: boolean;
  photographedColor: string | null;
}

export const HERO_CAMPAIGN_IMAGE = "/images/hero/auren-campaign-hero.jpg";
export const ATELIER_STORY_IMAGE = "/images/editorial/atelier-study.jpg";

export const COLLECTION_IMAGE_MAP: Record<string, string> = {
  "architectural-essentials": "/images/editorial/architectural-essentials.jpg",
  "tailored-form": "/images/editorial/tailored-form.jpg",
  "everyday-structure": "/images/editorial/everyday-structure.jpg",
};

interface ProductMediaViews {
  front: string;
  angle: string;
  detail: string;
  editorial?: string;
}

interface ProductMediaEntry extends ProductMediaViews {
  photographedColor: string;
  colors?: Record<string, Partial<ProductMediaViews>>;
}

export const PRODUCT_IMAGE_MAP: Record<string, ProductMediaEntry> = {
  "unlined-architectural-mac": {
    photographedColor: "Stone",
    front: "/images/products/unlined-architectural-mac/front.jpg",
    angle: "/images/products/unlined-architectural-mac/angle.jpg",
    detail: "/images/products/unlined-architectural-mac/detail.jpg",
    editorial: "/images/products/unlined-architectural-mac/editorial.jpg",
  },
  "cropped-wool-blouson": {
    photographedColor: "Charcoal",
    front: "/images/products/cropped-wool-blouson/front.jpg",
    angle: "/images/products/cropped-wool-blouson/angle.jpg",
    detail: "/images/products/cropped-wool-blouson/detail.jpg",
    editorial: "/images/products/cropped-wool-blouson/editorial.jpg",
  },
  "double-pleated-wool-trouser": {
    photographedColor: "Charcoal",
    front: "/images/products/double-pleated-wool-trouser/front.jpg",
    angle: "/images/products/double-pleated-wool-trouser/angle.jpg",
    detail: "/images/products/double-pleated-wool-trouser/detail.jpg",
    editorial: "/images/products/double-pleated-wool-trouser/editorial.jpg",
  },
  "cropped-drawstring-trouser": {
    photographedColor: "Black",
    front: "/images/products/cropped-drawstring-trouser/front.jpg",
    angle: "/images/products/cropped-drawstring-trouser/angle.jpg",
    detail: "/images/products/cropped-drawstring-trouser/detail.jpg",
  },
  "stand-collar-twill-shirt": {
    photographedColor: "Stone",
    front: "/images/products/stand-collar-twill-shirt/front.jpg",
    angle: "/images/products/stand-collar-twill-shirt/angle.jpg",
    detail: "/images/products/stand-collar-twill-shirt/detail.jpg",
  },
  "selvedge-straight-denim": {
    photographedColor: "Black",
    front: "/images/products/selvedge-straight-denim/front.jpg",
    angle: "/images/products/selvedge-straight-denim/angle.jpg",
    detail: "/images/products/selvedge-straight-denim/detail.jpg",
    editorial: "/images/products/selvedge-straight-denim/editorial.jpg",
  },
  "minimal-leather-belt": {
    photographedColor: "Black",
    front: "/images/products/minimal-leather-belt/front.jpg",
    angle: "/images/products/minimal-leather-belt/angle.jpg",
    detail: "/images/products/minimal-leather-belt/detail.jpg",
    editorial: "/images/products/minimal-leather-belt/editorial.jpg",
  },
  "fine-merino-crewneck": {
    photographedColor: "Charcoal",
    front: "/images/products/fine-merino-crewneck/front.jpg",
    angle: "/images/products/fine-merino-crewneck/angle.jpg",
    detail: "/images/products/fine-merino-crewneck/detail.jpg",
    editorial: "/images/products/fine-merino-crewneck/editorial.jpg",
  },
  "heavyweight-jersey-tee": {
    photographedColor: "Warm White",
    front: "/images/products/heavyweight-jersey-tee/front.jpg",
    angle: "/images/products/heavyweight-jersey-tee/angle.jpg",
    detail: "/images/products/heavyweight-jersey-tee/detail.jpg",
    editorial: "/images/products/heavyweight-jersey-tee/editorial.jpg",
  },
  "boxy-poplin-overshirt": {
    photographedColor: "Warm White",
    front: "/images/products/boxy-poplin-overshirt/front.jpg",
    angle: "/images/products/boxy-poplin-overshirt/angle.jpg",
    detail: "/images/products/boxy-poplin-overshirt/detail.jpg",
    editorial: "/images/products/boxy-poplin-overshirt/editorial.jpg",
  },
};

export function getCollectionHeroImage(
  slug: string,
  backendHeroImagePath?: string | null
): string | null {
  if (backendHeroImagePath) return backendHeroImagePath;
  return COLLECTION_IMAGE_MAP[slug] ?? null;
}

export function getProductPrimaryImage(
  slug: string,
  backendImagePath?: string | null,
  colorName?: string | null
): string | null {
  if (backendImagePath) return backendImagePath;
  const entry = PRODUCT_IMAGE_MAP[slug];
  if (!entry) return null;
  if (colorName && colorName.toLowerCase() !== entry.photographedColor.toLowerCase()) {
    return null;
  }
  return entry.front;
}

export function getProductHoverImage(slug: string): string | null {
  return PRODUCT_IMAGE_MAP[slug]?.angle ?? null;
}

function buildMappedGallery(
  slug: string,
  productName: string,
  entry: ProductMediaEntry
): MappedGalleryImage[] {
  const gallery: MappedGalleryImage[] = [
    {
      id: `${slug}-front`,
      image_path: entry.front,
      alt_text: `${productName} in ${entry.photographedColor} — Front view`,
      color_name: entry.photographedColor,
      display_order: 0,
      is_primary: true,
      view_label: "Front View",
    },
    {
      id: `${slug}-angle`,
      image_path: entry.angle,
      alt_text: `${productName} in ${entry.photographedColor} — Alternate angle`,
      color_name: entry.photographedColor,
      display_order: 1,
      is_primary: false,
      view_label: "Alternate Angle",
    },
    {
      id: `${slug}-detail`,
      image_path: entry.detail,
      alt_text: `${productName} in ${entry.photographedColor} — Fabric & construction detail`,
      color_name: entry.photographedColor,
      display_order: 2,
      is_primary: false,
      view_label: "Fabric & Detail",
    },
  ];

  if (entry.editorial) {
    gallery.push({
      id: `${slug}-editorial`,
      image_path: entry.editorial,
      alt_text: `${productName} in ${entry.photographedColor} — Editorial look`,
      color_name: entry.photographedColor,
      display_order: 3,
      is_primary: false,
      view_label: "Editorial Look",
    });
  }

  return gallery;
}

export function getProductGalleryForColor(
  slug: string,
  productName: string,
  selectedColor: string,
  backendImages?: ProductImage[]
): ProductColorGalleryResult {
  const validBackend = (backendImages ?? []).filter((img) =>
    Boolean(img.image_path)
  );
  if (validBackend.length > 0) {
    const colorMatched = validBackend.filter(
      (img) =>
        img.color_name &&
        img.color_name.toLowerCase() === selectedColor.toLowerCase()
    );
    if (colorMatched.length > 0) {
      const mapped = colorMatched.map((img, idx) => ({
        ...img,
        view_label: idx === 0 ? "Front View" : `View ${idx + 1}`,
      }));
      return {
        images: mapped,
        referenceImages: mapped,
        isColorMatched: true,
        photographedColor: selectedColor,
      };
    }
  }

  const entry = PRODUCT_IMAGE_MAP[slug];
  if (!entry) {
    return {
      images: [],
      referenceImages: [],
      isColorMatched: false,
      photographedColor: null,
    };
  }

  const refGallery = buildMappedGallery(slug, productName, entry);

  // Check if genuine colour-specific photos are mapped under entry.colors
  const colorEntryKey = Object.keys(entry.colors ?? {}).find(
    (k) => k.toLowerCase() === selectedColor.toLowerCase()
  );
  const colorViews = colorEntryKey ? entry.colors?.[colorEntryKey] : undefined;
  if (colorViews?.front) {
    const colorGallery = buildMappedGallery(slug, productName, {
      photographedColor: selectedColor,
      front: colorViews.front,
      angle: colorViews.angle ?? colorViews.front,
      detail: colorViews.detail ?? colorViews.front,
      editorial: colorViews.editorial,
    });
    return {
      images: colorGallery,
      referenceImages: colorGallery,
      isColorMatched: true,
      photographedColor: selectedColor,
    };
  }

  const matchesPhotographed =
    !selectedColor ||
    selectedColor.toLowerCase() === entry.photographedColor.toLowerCase();

  if (matchesPhotographed) {
    return {
      images: refGallery,
      referenceImages: refGallery,
      isColorMatched: true,
      photographedColor: entry.photographedColor,
    };
  }

  return {
    images: [],
    referenceImages: refGallery,
    isColorMatched: false,
    photographedColor: entry.photographedColor,
  };
}
