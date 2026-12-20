/**
 * Clean integration boundary for future AUREN shopping intelligence
 * and product-knowledge retrieval.
 *
 * Milestone 3 intentionally avoids fabricating AI responses or connecting
 * to an unimplemented LLM endpoint.
 */

export interface ShoppingDiscoveryQuery {
  prompt: string;
  categorySlug?: string;
  productSlug?: string;
}

export interface ShoppingDiscoveryStatus {
  available: boolean;
  reason: string;
}

export function getShoppingAssistantStatus(): ShoppingDiscoveryStatus {
  return {
    available: false,
    reason:
      "Natural-language discovery and product Q&A retrieval will connect once the backend intelligence endpoint is enabled.",
  };
}
