import type {
  Address,
  AtelierManufacturingDetail,
  AtelierManufacturingSummary,
  AuthResponse,
  BespokeCommission,
  BespokeCommissionDetail,
  Cart,
  Category,
  ConsentAuditEntry,
  ContactInquiryResponse,
  Customer,
  CustomerConsent,
  FormConfigurationCreatePayload,
  FormConfigurationOut,
  FormConfigurationPreview,
  FormProductOptions,
  ManufacturingOrderDetail,
  MeasurementProfile,
  MeasurementProfileCreatePayload,
  MeasurementProfileUpdatePayload,
  Order,
  PaginatedProducts,
  ProductDetail,
} from "@/types/commerce";

export class ApiClientError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function clientFetch<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const response = await fetch(`/api/commerce${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    credentials: "same-origin",
  });

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const err = (await response.json()) as {
        detail?: string;
        errors?: Array<{ msg?: string }>;
      };
      if (err.errors?.length && err.errors[0]?.msg) {
        message = err.errors[0].msg;
      } else if (err.detail) {
        message = err.detail;
      }
    } catch {
      // ignore
    }
    throw new ApiClientError(message, response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

export const commerceApi = {
  getProducts: (query: URLSearchParams, options?: RequestInit) => {
    const qs = query.toString();
    return clientFetch<PaginatedProducts>(`/products${qs ? `?${qs}` : ""}`, options);
  },

  getProduct: (slug: string) =>
    clientFetch<ProductDetail>(`/products/${encodeURIComponent(slug)}`),

  getCategories: (department?: string, options?: RequestInit) => {
    const qs = department ? `?department=${encodeURIComponent(department)}` : "";
    return clientFetch<Category[]>(`/categories${qs}`, options);
  },

  getCart: () => clientFetch<Cart>("/cart"),

  addCartItem: (variant_id: string, quantity: number) =>
    clientFetch<Cart>("/cart/items", {
      method: "POST",
      body: JSON.stringify({ variant_id, quantity }),
    }),

  addConfiguredCartItem: (configuration_id: string, quantity: number) =>
    clientFetch<Cart>("/cart/items", {
      method: "POST",
      body: JSON.stringify({ configuration_id, quantity }),
    }),

  updateCartItem: (itemId: string, quantity: number) =>
    clientFetch<Cart>(`/cart/items/${encodeURIComponent(itemId)}`, {
      method: "PATCH",
      body: JSON.stringify({ quantity }),
    }),

  removeCartItem: (itemId: string) =>
    clientFetch<Cart>(`/cart/items/${encodeURIComponent(itemId)}`, {
      method: "DELETE",
    }),

  register: (payload: {
    email: string;
    password: string;
    first_name: string;
    last_name: string;
    phone?: string;
  }) =>
    clientFetch<AuthResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  login: (payload: { email: string; password: string }) =>
    clientFetch<AuthResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  logout: async () => {
    await fetch("/api/auth/logout", { method: "POST", credentials: "same-origin" });
  },

  getMe: () => clientFetch<Customer>("/account/me"),

  updateMe: (payload: {
    first_name?: string;
    last_name?: string;
    phone?: string;
    default_address?: Address;
  }) =>
    clientFetch<Customer>("/account/me", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  getMyOrders: () => clientFetch<Order[]>("/account/orders"),

  checkout: (payload: {
    email: string;
    shipping_address: Address;
    billing_address?: Address;
    shipping_method: "Standard" | "Express";
    simulate_payment: boolean;
    confirm_reprice?: boolean;
  }) =>
    clientFetch<Order>("/checkout", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getManufacturingOrder: (productionCode: string) =>
    clientFetch<ManufacturingOrderDetail>(`/mfg/orders/${productionCode}`),

  submitContact: (payload: {
    name: string;
    email: string;
    subject: string;
    message: string;
  }) =>
    clientFetch<ContactInquiryResponse>("/contact", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  previewFormConfiguration: (payload: FormConfigurationCreatePayload) =>
    clientFetch<FormConfigurationPreview>("/form/configurations/preview", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  createFormConfiguration: (payload: FormConfigurationCreatePayload) =>
    clientFetch<FormConfigurationOut>("/form/configurations", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getConsents: () => clientFetch<CustomerConsent[]>("/account/consents"),

  getConsentHistory: () => clientFetch<ConsentAuditEntry[]>("/account/consents/history"),

  updateConsent: (payload: { consent_type: string; granted: boolean; policy_version?: string }) =>
    clientFetch<CustomerConsent>("/account/consents", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getMeasurements: () => clientFetch<MeasurementProfile[]>("/account/measurements"),

  createMeasurement: (payload: MeasurementProfileCreatePayload) =>
    clientFetch<MeasurementProfile>("/account/measurements", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateMeasurement: (profileId: string, payload: MeasurementProfileUpdatePayload) =>
    clientFetch<MeasurementProfile>(`/account/measurements/${profileId}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  deleteMeasurement: (profileId: string) =>
    clientFetch<void>(`/account/measurements/${profileId}`, {
      method: "DELETE",
    }),

  getFormProductOptions: (slug: string) =>
    clientFetch<FormProductOptions>(`/form/products/${slug}/options`),

  listBespokeCommissions: () =>
    clientFetch<BespokeCommission[]>("/bespoke/commissions"),

  getBespokeCommissionDetail: (commissionId: string) =>
    clientFetch<BespokeCommissionDetail>(`/bespoke/commissions/${commissionId}`),

  createBespokeCommission: (payload: {
    product_slug: string;
    consultation_notes: string;
  }) =>
    clientFetch<BespokeCommission>("/bespoke/commissions", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  requestCommissionRevision: (commissionId: string, notes: string) =>
    clientFetch<BespokeCommissionDetail>(
      `/bespoke/commissions/${commissionId}/request-revision`,
      {
        method: "POST",
        body: JSON.stringify({ notes }),
      }
    ),

  approveCommissionRevision: (
    commissionId: string,
    payload: { pattern_revision_id: string; notes: string }
  ) =>
    clientFetch<BespokeCommission>(`/bespoke/commissions/${commissionId}/approve`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listAtelierOrders: (params?: {
    status_filter?: string;
    assigned_filter?: string;
    search?: string;
  }) => {
    const sp = new URLSearchParams();
    if (params?.status_filter) sp.set("status_filter", params.status_filter);
    if (params?.assigned_filter) sp.set("assigned_filter", params.assigned_filter);
    if (params?.search) sp.set("search", params.search);
    const qs = sp.toString();
    return clientFetch<AtelierManufacturingSummary[]>(
      `/atelier/mfg/orders${qs ? `?${qs}` : ""}`
    );
  },

  getAtelierOrderDetail: (productionCode: string) =>
    clientFetch<AtelierManufacturingDetail>(`/atelier/mfg/orders/${productionCode}`),

  transitionManufacturingStage: (
    productionCode: string,
    payload: { to_status: string; reason: string }
  ) =>
    clientFetch<ManufacturingOrderDetail>(`/mfg/orders/${productionCode}/stage`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  addAtelierOrderNote: (productionCode: string, note: string) =>
    clientFetch<AtelierManufacturingDetail>(
      `/atelier/mfg/orders/${productionCode}/notes`,
      {
        method: "POST",
        body: JSON.stringify({ note }),
      }
    ),

  releaseAtelierAssignment: (productionCode: string) =>
    clientFetch<{ target_id: string; assigned_atelier_id: string | null }>(
      `/atelier/mfg/orders/${productionCode}/release`,
      { method: "POST" }
    ),

  assignManufacturingStaff: (
    productionCode: string,
    payload: { staff_id: string; reason: string }
  ) =>
    clientFetch<{ target_id: string; assigned_atelier_id: string }>(
      `/admin/mfg/orders/${productionCode}/assign`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    ),

  grantMeasurementAccess: (
    productionCode: string,
    payload: { staff_id: string; expires_hours?: number }
  ) =>
    clientFetch<{ grant_id: string; expires_at: string }>(
      `/admin/mfg/orders/${productionCode}/grants`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    ),

  readOrderMeasurements: (productionCode: string) =>
    clientFetch<{ production_code: string; measurements: Record<string, number> }>(
      `/mfg/orders/${productionCode}/measurements`
    ),

  getProductReviews: (
    slug: string,
    params?: {
      sort?: string;
      verified_only?: boolean;
      rating?: number;
      fit_feedback?: string;
      page?: number;
    }
  ) => {
    const qs = new URLSearchParams();
    if (params?.sort) qs.set("sort", params.sort);
    if (params?.verified_only) qs.set("verified_only", "true");
    if (params?.rating) qs.set("rating", String(params.rating));
    if (params?.fit_feedback) qs.set("fit_feedback", params.fit_feedback);
    if (params?.page) qs.set("page", String(params.page));
    const q = qs.toString();
    return clientFetch<import("@/types/commerce").ProductReviewSummary>(
      `/products/${encodeURIComponent(slug)}/reviews${q ? `?${q}` : ""}`
    );
  },

  createProductReview: (
    slug: string,
    payload: {
      rating: number;
      title: string;
      body: string;
      fit_feedback?: "RUNS_SMALL" | "TRUE_TO_SIZE" | "RUNS_LARGE" | null;
      attributes?: {
        quality_rating?: number | null;
        fit_rating?: number | null;
        comfort_rating?: number | null;
        value_rating?: number | null;
      };
    }
  ) =>
    clientFetch<import("@/types/commerce").ProductReview>(
      `/products/${encodeURIComponent(slug)}/reviews`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    ),

  updateProductReview: (
    reviewId: string,
    payload: {
      rating?: number;
      title?: string;
      body?: string;
      fit_feedback?: "RUNS_SMALL" | "TRUE_TO_SIZE" | "RUNS_LARGE" | null;
    }
  ) =>
    clientFetch<import("@/types/commerce").ProductReview>(
      `/reviews/${encodeURIComponent(reviewId)}`,
      {
        method: "PATCH",
        body: JSON.stringify(payload),
      }
    ),

  voteReviewHelpful: (reviewId: string) =>
    clientFetch<{ helpful_count: number; voted: boolean }>(
      `/reviews/${encodeURIComponent(reviewId)}/vote`,
      { method: "POST" }
    ),

  reportReview: (reviewId: string, reason: string, details = "") =>
    clientFetch<{ status: string }>(
      `/reviews/${encodeURIComponent(reviewId)}/report`,
      {
        method: "POST",
        body: JSON.stringify({ reason, details }),
      }
    ),

  getFitGuide: (slug: string) =>
    clientFetch<import("@/types/commerce").ProductFitGuide>(
      `/products/${encodeURIComponent(slug)}/fit-guide`
    ),

  getFitRecommendation: (
    slug: string,
    payload: {
      chest_cm?: number;
      waist_cm?: number;
      hip_cm?: number;
      shoulder_cm?: number;
      foot_length_cm?: number;
      use_saved_profile?: boolean;
    }
  ) =>
    clientFetch<import("@/types/commerce").FitRecommendationResult>(
      `/products/${encodeURIComponent(slug)}/fit-recommendation`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    ),

  getWishlist: () =>
    clientFetch<import("@/types/commerce").WishlistState>("/wishlist"),

  getWishlistCount: () =>
    clientFetch<import("@/types/commerce").WishlistCount>("/wishlist/count"),

  addToWishlist: (productId: string) =>
    clientFetch<import("@/types/commerce").WishlistState>("/wishlist/items", {
      method: "POST",
      body: JSON.stringify({ product_id: productId }),
    }),

  removeFromWishlist: (productId: string) =>
    clientFetch<import("@/types/commerce").WishlistState>(
      `/wishlist/items/${encodeURIComponent(productId)}`,
      { method: "DELETE" }
    ),

  createSavedCollection: (name: string) =>
    clientFetch<import("@/types/commerce").SavedCollection>(
      "/wishlist/collections",
      {
        method: "POST",
        body: JSON.stringify({ name }),
      }
    ),

  renameSavedCollection: (collectionId: string, name: string) =>
    clientFetch<import("@/types/commerce").SavedCollection>(
      `/wishlist/collections/${encodeURIComponent(collectionId)}`,
      {
        method: "PATCH",
        body: JSON.stringify({ name }),
      }
    ),

  deleteSavedCollection: (collectionId: string) =>
    clientFetch<import("@/types/commerce").WishlistState>(
      `/wishlist/collections/${encodeURIComponent(collectionId)}`,
      { method: "DELETE" }
    ),

  addToSavedCollection: (collectionId: string, productId: string) =>
    clientFetch<import("@/types/commerce").WishlistState>(
      `/wishlist/collections/${encodeURIComponent(collectionId)}/items`,
      {
        method: "POST",
        body: JSON.stringify({ product_id: productId }),
      }
    ),

  removeFromSavedCollection: (collectionId: string, productId: string) =>
    clientFetch<import("@/types/commerce").WishlistState>(
      `/wishlist/collections/${encodeURIComponent(collectionId)}/items/${encodeURIComponent(productId)}`,
      { method: "DELETE" }
    ),

  mergeWishlist: () =>
    clientFetch<import("@/types/commerce").WishlistMergeResult>(
      "/wishlist/merge",
      { method: "POST" }
    ),

  getRecentlyViewed: () =>
    clientFetch<import("@/types/commerce").RecentlyViewedState>(
      "/discovery/recently-viewed"
    ),

  recordRecentlyViewed: (productId: string) =>
    clientFetch<import("@/types/commerce").RecentlyViewedState>(
      "/discovery/recently-viewed",
      {
        method: "POST",
        body: JSON.stringify({ product_id: productId }),
      }
    ),

  removeRecentlyViewed: (productId: string) =>
    clientFetch<import("@/types/commerce").RecentlyViewedState>(
      `/discovery/recently-viewed/${encodeURIComponent(productId)}`,
      { method: "DELETE" }
    ),

  clearRecentlyViewed: () =>
    clientFetch<import("@/types/commerce").RecentlyViewedState>(
      "/discovery/recently-viewed",
      { method: "DELETE" }
    ),

  getComparison: () =>
    clientFetch<import("@/types/commerce").ComparisonState>(
      "/discovery/comparison"
    ),

  addToComparison: (productId: string) =>
    clientFetch<import("@/types/commerce").ComparisonState>(
      "/discovery/comparison/items",
      {
        method: "POST",
        body: JSON.stringify({ product_id: productId }),
      }
    ),

  removeFromComparison: (productId: string) =>
    clientFetch<import("@/types/commerce").ComparisonState>(
      `/discovery/comparison/items/${encodeURIComponent(productId)}`,
      { method: "DELETE" }
    ),

  clearComparison: () =>
    clientFetch<import("@/types/commerce").ComparisonState>(
      "/discovery/comparison",
      { method: "DELETE" }
    ),

  conciergeChat: (payload: {
    message: string;
    session_id?: string;
    reset_session?: boolean;
    department_slug?: string;
    in_stock_only?: boolean;
    context_slug?: string;
  }) =>
    clientFetch<import("@/types/commerce").ConciergeChatResponse>(
      "/concierge/chat",
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    ),

  resetConciergeSession: (sessionId?: string) =>
    clientFetch<{ session_id: string }>(
      `/concierge/session/reset${sessionId ? `?session_id=${encodeURIComponent(sessionId)}` : ""}`,
      { method: "POST" }
    ),

  getConciergePreferences: () =>
    clientFetch<import("@/types/commerce").ConciergePreferences>(
      "/concierge/preferences"
    ),

  updateConciergePreferences: (
    payload: Omit<import("@/types/commerce").ConciergePreferences, "updated_at">
  ) =>
    clientFetch<import("@/types/commerce").ConciergePreferences>(
      "/concierge/preferences",
      {
        method: "PUT",
        body: JSON.stringify(payload),
      }
    ),

  deleteConciergePreferences: () =>
    clientFetch<void>("/concierge/preferences", { method: "DELETE" }),

  submitProductEnquiry: (
    slug: string,
    payload: {
      variant_id?: string | null;
      customer_name: string;
      customer_email: string;
      message?: string;
      consent_granted: boolean;
    }
  ) =>
    clientFetch<{
      id: string;
      product_id: string;
      variant_id?: string | null;
      status: string;
      created_at: string;
    }>(`/products/${encodeURIComponent(slug)}/enquire`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getWardrobeItems: (params?: {
    category?: string;
    color?: string;
    q?: string;
    favourites_only?: boolean;
  }) => {
    const sp = new URLSearchParams();
    if (params?.category) sp.set("category", params.category);
    if (params?.color) sp.set("color", params.color);
    if (params?.q) sp.set("q", params.q);
    if (params?.favourites_only) sp.set("favourites_only", "true");
    const qs = sp.toString();
    return clientFetch<import("@/types/commerce").WardrobeListResponse>(
      `/intelligence/wardrobe/items${qs ? `?${qs}` : ""}`
    );
  },

  createManualWardrobeItem: (payload: {
    category: string;
    garment_type: string;
    name: string;
    notes?: string;
    dominant_colors?: string[];
    pattern?: string;
    silhouette?: string;
    style?: string;
    material?: string | null;
    material_confirmed?: boolean;
  }) =>
    clientFetch<import("@/types/commerce").WardrobeItem>(
      "/intelligence/wardrobe/items",
      { method: "POST", body: JSON.stringify(payload) }
    ),

  uploadWardrobeItem: async (file: File, hintName = "") => {
    const fd = new FormData();
    fd.append("file", file);
    if (hintName) fd.append("hint_name", hintName);
    const res = await fetch("/api/commerce/intelligence/wardrobe/items/upload", {
      method: "POST",
      body: fd,
      credentials: "include",
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: "Upload failed" }));
      throw new Error(err.detail || "Upload failed");
    }
    return (await res.json()) as import("@/types/commerce").WardrobeItem;
  },

  confirmWardrobeItem: (
    itemId: string,
    payload: {
      category: string;
      garment_type: string;
      name: string;
      dominant_colors: string[];
      pattern: string;
      silhouette: string;
      style: string;
      material?: string | null;
      material_confirmed?: boolean;
      notes?: string;
    }
  ) =>
    clientFetch<import("@/types/commerce").WardrobeItem>(
      `/intelligence/wardrobe/items/${itemId}/confirm`,
      { method: "POST", body: JSON.stringify(payload) }
    ),

  updateWardrobeItem: (
    itemId: string,
    payload: {
      category?: string;
      garment_type?: string;
      name?: string;
      notes?: string;
      is_favourite?: boolean;
      dominant_colors?: string[];
      pattern?: string;
      silhouette?: string;
      style?: string;
      material?: string | null;
      material_confirmed?: boolean;
    }
  ) =>
    clientFetch<import("@/types/commerce").WardrobeItem>(
      `/intelligence/wardrobe/items/${itemId}`,
      { method: "PATCH", body: JSON.stringify(payload) }
    ),

  deleteWardrobeItem: (itemId: string) =>
    clientFetch<void>(`/intelligence/wardrobe/items/${itemId}`, {
      method: "DELETE",
    }),

  addVerifiedPurchaseToWardrobe: (orderItemId: string, notes = "") =>
    clientFetch<import("@/types/commerce").WardrobeItem>(
      "/intelligence/wardrobe/from-order-item",
      {
        method: "POST",
        body: JSON.stringify({ order_item_id: orderItemId, notes }),
      }
    ),

  getWardrobeOutfits: () =>
    clientFetch<import("@/types/commerce").WardrobeOutfit[]>(
      "/intelligence/wardrobe/outfits"
    ),

  createWardrobeOutfit: (payload: {
    name: string;
    occasion?: string;
    notes?: string;
    wardrobe_item_ids: string[];
  }) =>
    clientFetch<import("@/types/commerce").WardrobeOutfit>(
      "/intelligence/wardrobe/outfits",
      { method: "POST", body: JSON.stringify(payload) }
    ),

  deleteWardrobeOutfit: (outfitId: string) =>
    clientFetch<void>(`/intelligence/wardrobe/outfits/${outfitId}`, {
      method: "DELETE",
    }),

  grantWardrobeConsent: (granted: boolean) =>
    clientFetch<unknown>("/account/consents", {
      method: "POST",
      body: JSON.stringify({
        consent_type: "WARDROBE_STORAGE",
        granted,
        policy_version: "2026-12",
      }),
    }),

  stylistRecommend: (payload: {
    prompt: string;
    occasion?: string;
    weather?: string;
    budget_max_inr?: number;
  }) =>
    clientFetch<import("@/types/commerce").StylistRecommendResponse>(
      "/intelligence/stylist/recommend",
      { method: "POST", body: JSON.stringify(payload) }
    ),

  getStylistHistory: () =>
    clientFetch<import("@/types/commerce").StylistRecommendResponse[]>(
      "/intelligence/stylist/history"
    ),

  saveStylistOutfit: (outfitId: string) =>
    clientFetch<import("@/types/commerce").StylistSaveOutfitResponse>(
      `/intelligence/stylist/outfits/${encodeURIComponent(outfitId)}/save`,
      { method: "POST" }
    ),

  getStylistAlternatives: (outfitId: string) =>
    clientFetch<import("@/types/commerce").StylistRecommendResponse>(
      `/intelligence/stylist/outfits/${encodeURIComponent(outfitId)}/alternatives`,
      { method: "POST" }
    ),

  visualizerCompose: (payload: {
    title?: string;
    stylist_outfit_id?: string | null;
    product_ids?: string[];
    wardrobe_item_ids?: string[];
    scene?: string;
    visual_style?: string;
  }) =>
    clientFetch<import("@/types/commerce").VisualizerComposeResponse>(
      "/intelligence/visualizer/compose",
      { method: "POST", body: JSON.stringify(payload) }
    ),

  visualizerGenerate: (payload: {
    title?: string;
    stylist_outfit_id?: string | null;
    product_ids?: string[];
    wardrobe_item_ids?: string[];
    scene?: string;
    visual_style?: string;
    idempotency_key?: string;
  }) =>
    clientFetch<import("@/types/commerce").VisualizerOut>(
      "/intelligence/visualizer/generate",
      { method: "POST", body: JSON.stringify(payload) }
    ),

  getVisualizerHistory: () =>
    clientFetch<import("@/types/commerce").VisualizerOut[]>(
      "/intelligence/visualizer/history"
    ),

  saveVisualization: (visualizationId: string) =>
    clientFetch<import("@/types/commerce").VisualizerOut>(
      `/intelligence/visualizer/${encodeURIComponent(visualizationId)}/save`,
      { method: "POST" }
    ),

  deleteVisualization: (visualizationId: string) =>
    clientFetch<void>(
      `/intelligence/visualizer/${encodeURIComponent(visualizationId)}`,
      { method: "DELETE" }
    ),

  getTryOnBodyModel: () =>
    clientFetch<import("@/types/commerce").BodyModelResponse>(
      "/intelligence/tryon/body-model"
    ),

  saveTryOnCameraEstimate: (payload: {
    height_cm?: number | null;
    shoulder_cm?: number | null;
    chest_cm?: number | null;
    waist_cm?: number | null;
    hip_cm?: number | null;
    inseam_cm?: number | null;
    arm_length_cm?: number | null;
    confidence?: number;
    confirm_overwrite?: boolean;
  }) =>
    clientFetch<import("@/types/commerce").BodyModelResponse>(
      "/intelligence/tryon/camera-estimate",
      { method: "POST", body: JSON.stringify(payload) }
    ),

  confirmTryOnMeasurements: (payload: {
    height_cm?: number | null;
    shoulder_cm?: number | null;
    chest_cm?: number | null;
    waist_cm?: number | null;
    hip_cm?: number | null;
    inseam_cm?: number | null;
    arm_length_cm?: number | null;
  }) =>
    clientFetch<import("@/types/commerce").BodyModelResponse>(
      "/intelligence/tryon/confirm-measurements",
      { method: "POST", body: JSON.stringify(payload) }
    ),

  submitVideoCalibration: (payload: {
    height_cm: number;
    capture_mode: "GUIDED_VIDEO" | "PHOTO_FALLBACK";
    angles_captured: ("FRONT" | "SIDE" | "LEFT_SIDE" | "RIGHT_SIDE" | "REAR" | "TURNAROUND_360")[];
    lighting_score: number;
    framing_score: number;
    visibility_ok: boolean;
    shoulder_cm?: number | null;
    chest_cm?: number | null;
    waist_cm?: number | null;
    hip_cm?: number | null;
    inseam_cm?: number | null;
    arm_length_cm?: number | null;
    estimated_complexion_hex?: string | null;
    estimated_complexion_label?: string | null;
    confidence?: number;
    confirm_overwrite?: boolean;
  }) =>
    clientFetch<import("@/types/commerce").BodyModelResponse>(
      "/intelligence/tryon/video-capture",
      { method: "POST", body: JSON.stringify(payload) }
    ),

  reconstructFromVideo: (
    payload: {
      height_cm: number;
      frames: {
        angle: "FRONT" | "SIDE" | "LEFT_SIDE" | "RIGHT_SIDE" | "REAR" | "TURNAROUND_360";
        image_b64: string;
      }[];
      confirm_overwrite?: boolean;
    },
    signal?: AbortSignal
  ) =>
    clientFetch<import("@/types/commerce").BodyModelResponse>(
      "/intelligence/tryon/reconstruct-from-video",
      { method: "POST", body: JSON.stringify(payload), signal }
    ),

  approveReconstruction: () =>
    clientFetch<import("@/types/commerce").BodyModelResponse>(
      "/intelligence/tryon/approve-reconstruction",
      { method: "POST" }
    ),

  updateTryOnAppearance: (payload: {
    complexion_hex: string;
    complexion_label: string;
    hair_style: "SHORT_TAPER" | "TEXTURED_CROP" | "SIDE_PART" | "BUZZ" | "LONG_SWEPT";
    hair_hex: string;
    confirm: boolean;
  }) =>
    clientFetch<import("@/types/commerce").AppearanceProfile>(
      "/intelligence/tryon/appearance",
      { method: "POST", body: JSON.stringify(payload) }
    ),

  createTryOnSession: (payload: {
    product_id?: string;
    product_slug?: string;
    color_name?: string | null;
    size?: string | null;
  }) =>
    clientFetch<import("@/types/commerce").TryOnSession>(
      "/intelligence/tryon/session",
      { method: "POST", body: JSON.stringify(payload) }
    ),

  saveTryOnVisualization: (payload: {
    product_id: string;
    color_name?: string | null;
    size?: string | null;
    title?: string;
    notes?: string;
    idempotency_key?: string;
  }) =>
    clientFetch<import("@/types/commerce").TryOnSavedItem>(
      "/intelligence/tryon/save",
      { method: "POST", body: JSON.stringify(payload) }
    ),

  getTryOnHistory: () =>
    clientFetch<import("@/types/commerce").TryOnSavedItem[]>(
      "/intelligence/tryon/history"
    ),

  deleteTryOnVisualization: (visualizationId: string) =>
    clientFetch<void>(
      `/intelligence/tryon/${encodeURIComponent(visualizationId)}`,
      { method: "DELETE" }
    ),

  transitionOrderFulfilment: (
    orderNumber: string,
    payload: {
      fulfilment_status:
        | "PROCESSING"
        | "SHIPPED"
        | "DELIVERED"
        | "CANCELLED"
        | "RETURNED"
        | "REFUNDED";
      order_item_id?: string;
      reason?: string;
    }
  ) =>
    clientFetch<import("@/types/commerce").Order>(
      `/orders/${encodeURIComponent(orderNumber)}/fulfilment`,
      { method: "POST", body: JSON.stringify(payload) }
    ),

  purgeWardrobe: () =>
    clientFetch<{ purged_items: number }>("/intelligence/wardrobe/purge", {
      method: "POST",
    }),

  getProductIntelligence: (slug: string) =>
    clientFetch<import("@/types/commerce").ProductIntelligenceResponse>(
      `/products/${encodeURIComponent(slug)}/intelligence`
    ),

  getUnifiedCustomerContext: (bypassCache = false) =>
    clientFetch<import("@/types/commerce").UnifiedCustomerContext>(
      `/intelligence/unified/context${bypassCache ? "?bypass_cache=true" : ""}`
    ),

  generateOccasionOutfit: (payload: {
    occasion: string;
    climate_or_context?: string;
    budget_max_paise?: number | null;
    prefer_owned_wardrobe?: boolean;
    use_llm_enhancement?: boolean;
  }) =>
    clientFetch<import("@/types/commerce").OccasionOutfitResponse>(
      "/intelligence/unified/occasion-outfit",
      { method: "POST", body: JSON.stringify(payload) }
    ),

  recordIntelligenceFeedback: (payload: {
    feedback_type:
      | "USEFUL"
      | "NOT_USEFUL"
      | "FIT_CORRECT"
      | "FIT_INCORRECT"
      | "STYLE_MATCH"
      | "STYLE_MISMATCH"
      | "SAVED_OUTFIT"
      | "PURCHASED"
      | "REJECTED";
    product_id?: string;
    category_slug?: string;
    target_style?: string;
    target_color?: string;
    note?: string;
  }) =>
    clientFetch<import("@/types/commerce").IntelligenceFeedbackResponse>(
      "/intelligence/unified/feedback",
      { method: "POST", body: JSON.stringify(payload) }
    ),

  getFitProfileStatus: () =>
    clientFetch<import("@/types/commerce").FitProfileStatus>(
      "/intelligence/fit/profile-status"
    ),

  fitIntelligenceRecommend: (payload: {
    product_id?: string;
    product_slug?: string;
    fit_preference?: "SLIM" | "REGULAR" | "RELAXED";
    use_saved_profile?: boolean;
    chest_cm?: number;
    waist_cm?: number;
    hip_cm?: number;
    shoulder_cm?: number;
    sleeve_cm?: number;
    inseam_cm?: number;
    foot_length_cm?: number;
  }) =>
    clientFetch<import("@/types/commerce").FitIntelligenceRecommendResult>(
      "/intelligence/fit/recommend",
      { method: "POST", body: JSON.stringify(payload) }
    ),

  getCustomFitEligibility: (productId: string) =>
    clientFetch<import("@/types/commerce").CustomFitEligibility>(
      `/intelligence/fit/products/${encodeURIComponent(productId)}/eligibility`
    ),

  createSavedCustomConfig: (payload: {
    product_slug: string;
    base_pattern_id: string;
    fabric_id: string;
    fit_preference?: string;
    selected_option_ids?: string[];
    measurement_profile_id?: string | null;
    monogram_text?: string | null;
    notes?: string | null;
    confirm_configuration?: boolean;
  }) =>
    clientFetch<import("@/types/commerce").SavedCustomConfig>(
      "/intelligence/fit/custom-configurations",
      { method: "POST", body: JSON.stringify(payload) }
    ),

  getSavedCustomConfigs: () =>
    clientFetch<import("@/types/commerce").SavedCustomConfig[]>(
      "/intelligence/fit/custom-configurations"
    ),

  deleteSavedCustomConfig: (configurationId: string) =>
    clientFetch<void>(
      `/intelligence/fit/custom-configurations/${encodeURIComponent(configurationId)}`,
      { method: "DELETE" }
    ),

  getCareOrders: () =>
    clientFetch<import("@/types/commerce").CareOrderSummary[]>(
      "/intelligence/care/orders"
    ),

  getProductCare: (productId: string, orderItemId?: string) => {
    const qs = orderItemId
      ? `?order_item_id=${encodeURIComponent(orderItemId)}`
      : "";
    return clientFetch<import("@/types/commerce").ProductCareDetails>(
      `/intelligence/care/products/${encodeURIComponent(productId)}${qs}`
    );
  },

  askCareQuestion: (payload: {
    product_id?: string;
    order_item_id?: string;
    question: string;
  }) =>
    clientFetch<import("@/types/commerce").CareAskResult>(
      "/intelligence/care/ask",
      { method: "POST", body: JSON.stringify(payload) }
    ),

  getCareHistory: () =>
    clientFetch<import("@/types/commerce").CareHistoryItem[]>(
      "/intelligence/care/history"
    ),

  getCareReminders: () =>
    clientFetch<import("@/types/commerce").CareReminder[]>(
      "/intelligence/care/reminders"
    ),

  createCareReminder: (payload: {
    product_id: string;
    order_item_id?: string;
    title: string;
    note?: string;
    scheduled_for: string;
    timezone: string;
    idempotency_key?: string;
  }) =>
    clientFetch<import("@/types/commerce").CareReminder>(
      "/intelligence/care/reminders",
      { method: "POST", body: JSON.stringify(payload) }
    ),

  updateCareReminder: (
    reminderId: string,
    payload: {
      title?: string;
      note?: string;
      scheduled_for?: string;
      timezone?: string;
      is_enabled?: boolean;
    }
  ) =>
    clientFetch<import("@/types/commerce").CareReminder>(
      `/intelligence/care/reminders/${encodeURIComponent(reminderId)}`,
      { method: "PATCH", body: JSON.stringify(payload) }
    ),

  deleteCareReminder: (reminderId: string) =>
    clientFetch<void>(
      `/intelligence/care/reminders/${encodeURIComponent(reminderId)}`,
      { method: "DELETE" }
    ),

  grantCareRemindersConsent: (granted: boolean) =>
    clientFetch<unknown>("/account/consents", {
      method: "POST",
      body: JSON.stringify({
        consent_type: "CARE_REMINDERS",
        granted,
        policy_version: "2026-12",
      }),
    }),

  assistantChat: (payload: {
    message: string;
    session_id?: string | null;
    context: {
      page_context: import("@/types/commerce").AssistantPageContext;
      product_id?: string | null;
      product_slug?: string | null;
      order_item_id?: string | null;
    };
    history: Array<{ role: "user" | "assistant"; content: string }>;
  }) =>
    clientFetch<import("@/types/commerce").AssistantChatResponse>(
      "/intelligence/assistant/chat",
      { method: "POST", body: JSON.stringify(payload) }
    ),

  assistantConfirm: (payload: {
    proposal_id: string;
    expected_payload_hash: string;
    decision: "APPROVED" | "REJECTED";
  }) =>
    clientFetch<import("@/types/commerce").AssistantConfirmResponse>(
      "/intelligence/assistant/confirm",
      { method: "POST", body: JSON.stringify(payload) }
    ),

  getPersonalisationProfile: () =>
    clientFetch<import("@/types/commerce").PersonalisationProfile>(
      "/personalisation/preferences"
    ),

  updatePersonalisationProfile: (payload: {
    preferred_categories?: string[];
    preferred_colors?: string[];
    excluded_colors?: string[];
    preferred_styles?: string[];
    preferred_materials?: string[];
    preferred_fits?: string[];
    preferred_occasions?: string[];
    excluded_categories?: string[];
    excluded_product_ids?: string[];
    appearance_preferences?: Record<string, string>;
    preferred_units?: "cm" | "in";
    preferred_sizes?: Record<string, string>;
    budget_min_paise?: number | null;
    budget_max_paise?: number | null;
  }) =>
    clientFetch<import("@/types/commerce").PersonalisationProfile>(
      "/personalisation/preferences",
      { method: "PUT", body: JSON.stringify(payload) }
    ),

  updatePersonalisationConsent: (payload: {
    personalisation_consent?: boolean;
    behavioural_consent?: boolean;
  }) =>
    clientFetch<import("@/types/commerce").PersonalisationProfile>(
      "/personalisation/consent",
      { method: "POST", body: JSON.stringify(payload) }
    ),

  resetPersonalisationProfile: () =>
    clientFetch<import("@/types/commerce").PersonalisationProfile>(
      "/personalisation/reset",
      { method: "POST" }
    ),

  getPersonalisedRecommendations: (params?: {
    department?: string;
    category?: string;
    product_id?: string;
    limit?: number;
  }) => {
    const sp = new URLSearchParams();
    if (params?.department) sp.set("department", params.department);
    if (params?.category) sp.set("category", params.category);
    if (params?.product_id) sp.set("product_id", params.product_id);
    if (params?.limit) sp.set("limit", String(params.limit));
    const qs = sp.toString();
    return clientFetch<import("@/types/commerce").PersonalisedRecommendations>(
      `/personalisation/recommendations${qs ? `?${qs}` : ""}`
    );
  },

  completeLookIntelligence: (params: {
    anchor_product_id: string;
    max_price_inr?: number;
    limit?: number;
  }) => {
    const sp = new URLSearchParams({
      anchor_product_id: params.anchor_product_id,
    });
    if (params.max_price_inr !== undefined)
      sp.set("max_price_inr", String(params.max_price_inr));
    if (params.limit !== undefined) sp.set("limit", String(params.limit));
    return clientFetch<import("@/types/commerce").CompleteLookResponse>(
      `/commerce-intelligence/complete-look?${sp.toString()}`
    );
  },

  getCartIntelligence: () =>
    clientFetch<import("@/types/commerce").CartIntelligenceResponse>(
      "/commerce-intelligence/cart-insights"
    ),

  getPostPurchaseInsights: () =>
    clientFetch<import("@/types/commerce").PostPurchaseInsightsResponse>(
      "/commerce-intelligence/post-purchase-insights"
    ),

  createWorkflow: (payload: {
    workflow_type: import("@/types/commerce").WorkflowType;
    goal_prompt: string;
    budget_max_inr?: number;
    occasion?: string;
    product_id?: string;
    collection_name?: string;
    idempotency_key?: string;
  }) =>
    clientFetch<import("@/types/commerce").CommerceWorkflow>("/workflows", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listWorkflows: () =>
    clientFetch<import("@/types/commerce").CommerceWorkflow[]>("/workflows"),

  approveWorkflow: (workflowId: string, expectedPayloadHash: string) =>
    clientFetch<import("@/types/commerce").CommerceWorkflow>(
      `/workflows/${encodeURIComponent(workflowId)}/approve`,
      {
        method: "POST",
        body: JSON.stringify({ expected_payload_hash: expectedPayloadHash }),
      }
    ),

  rejectWorkflow: (workflowId: string, notes = "") =>
    clientFetch<import("@/types/commerce").CommerceWorkflow>(
      `/workflows/${encodeURIComponent(workflowId)}/reject`,
      { method: "POST", body: JSON.stringify({ notes }) }
    ),

  cancelWorkflow: (workflowId: string) =>
    clientFetch<import("@/types/commerce").CommerceWorkflow>(
      `/workflows/${encodeURIComponent(workflowId)}/cancel`,
      { method: "POST" }
    ),

  resumeWorkflow: (workflowId: string) =>
    clientFetch<import("@/types/commerce").CommerceWorkflow>(
      `/workflows/${encodeURIComponent(workflowId)}/resume`,
      { method: "POST" }
    ),

  listAdminInventory: (params?: {
    q?: string;
    department?: string;
    stock_filter?: "zero" | "in_stock";
    limit?: number;
  }) => {
    const qs = new URLSearchParams();
    if (params?.q) qs.set("q", params.q);
    if (params?.department) qs.set("department", params.department);
    if (params?.stock_filter) qs.set("stock_filter", params.stock_filter);
    if (params?.limit) qs.set("limit", String(params.limit));
    const query = qs.toString();
    return clientFetch<import("@/types/commerce").InventoryOverview>(
      `/admin/inventory${query ? `?${query}` : ""}`
    );
  },

  receiveAdminInventory: (payload: {
    variant_id: string;
    quantity: number;
    reason: string;
    idempotency_key?: string;
  }) =>
    clientFetch<import("@/types/commerce").InventoryReceiveResponse>(
      "/admin/inventory/receive",
      { method: "POST", body: JSON.stringify(payload) }
    ),

  getAdminRecoveryStatus: () =>
    clientFetch<import("@/types/commerce").AdminRecoveryStatusResponse>(
      "/internal/recovery/admin-status"
    ),
};
