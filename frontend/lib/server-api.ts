import { getServerBackendUrl } from "@/lib/config";
import type {
  Category,
  Collection,
  CollectionDetail,
  FormProductOptions,
  FormProductSummary,
  Order,
  PaginatedProducts,
  ProductDetail,
  ProductReviewSummary,
} from "@/types/commerce";

export class BackendApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function serverFetch<T>(
  path: string,
  options?: { headers?: Record<string, string> }
): Promise<T> {
  const url = `${getServerBackendUrl()}/api/v1${path}`;
  const response = await fetch(url, {
    cache: "no-store",
    headers: options?.headers,
  });
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const data = (await response.json()) as { detail?: string };
      if (data.detail) detail = data.detail;
    } catch {
      // ignore non-json error body
    }
    throw new BackendApiError(detail, response.status);
  }
  return (await response.json()) as T;
}

export async function fetchCategories(department?: string): Promise<Category[]> {
  const qs = department ? `?department=${encodeURIComponent(department)}` : "";
  return serverFetch<Category[]>(`/categories${qs}`);
}

export async function fetchCollections(): Promise<Collection[]> {
  return serverFetch<Collection[]>("/collections");
}

export async function fetchCollectionBySlug(
  slug: string
): Promise<CollectionDetail> {
  return serverFetch<CollectionDetail>(
    `/collections/${encodeURIComponent(slug)}`
  );
}

export interface ProductQueryParams {
  department?: string;
  category?: string;
  collection?: string;
  new_arrival?: boolean;
  ready_to_ship?: boolean;
  size?: string;
  color?: string;
  q?: string;
  sort?: "newest" | "price_asc" | "price_desc";
  page?: number;
  page_size?: number;
}

export async function fetchProducts(
  params: ProductQueryParams = {}
): Promise<PaginatedProducts> {
  const search = new URLSearchParams();
  if (params.department) search.set("department", params.department);
  if (params.category) search.set("category", params.category);
  if (params.collection) search.set("collection", params.collection);
  if (params.new_arrival !== undefined) {
    search.set("new_arrival", String(params.new_arrival));
  }
  if (params.ready_to_ship !== undefined) {
    search.set("ready_to_ship", String(params.ready_to_ship));
  }
  if (params.size) search.set("size", params.size);
  if (params.color) search.set("color", params.color);
  if (params.q) search.set("q", params.q);
  if (params.sort) search.set("sort", params.sort);
  if (params.page) search.set("page", String(params.page));
  if (params.page_size) search.set("page_size", String(params.page_size));

  const qs = search.toString();
  return serverFetch<PaginatedProducts>(`/products${qs ? `?${qs}` : ""}`);
}

export async function fetchProductBySlug(slug: string): Promise<ProductDetail> {
  return serverFetch<ProductDetail>(`/products/${encodeURIComponent(slug)}`);
}

export async function fetchOrderByNumber(
  orderNumber: string,
  options?: { accessToken?: string; receiptToken?: string }
): Promise<Order> {
  const headers: Record<string, string> = {};
  if (options?.accessToken) {
    headers.Authorization = `Bearer ${options.accessToken}`;
  }
  if (options?.receiptToken) {
    headers["X-Order-Receipt-Token"] = options.receiptToken;
  }
  return serverFetch<Order>(`/orders/${encodeURIComponent(orderNumber)}`, {
    headers,
  });
}

export async function fetchFormProducts(): Promise<FormProductSummary[]> {
  return serverFetch<FormProductSummary[]>("/form/products");
}

export async function fetchFormProductOptions(
  slug: string
): Promise<FormProductOptions> {
  return serverFetch<FormProductOptions>(
    `/form/products/${encodeURIComponent(slug)}/options`
  );
}

export async function fetchProductReviews(
  slug: string
): Promise<ProductReviewSummary | null> {
  try {
    return await serverFetch<ProductReviewSummary>(
      `/products/${encodeURIComponent(slug)}/reviews`
    );
  } catch {
    return null;
  }
}
