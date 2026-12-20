"use client";

import { Heart } from "lucide-react";
import React, { useState } from "react";

import { useWishlist } from "@/hooks/useWishlist";

interface WishlistButtonProps {
  productId: string;
  productSlug: string;
  productName: string;
  variant?: "icon" | "button";
  className?: string;
}

export function WishlistButton({
  productId,
  productSlug,
  productName,
  variant = "icon",
  className = "",
}: WishlistButtonProps) {
  const { isSaved, toggleWishlist } = useWishlist();
  const [busy, setBusy] = useState(false);
  const saved = isSaved(productId);

  async function handleClick(e: React.MouseEvent) {
    e.preventDefault();
    e.stopPropagation();
    if (busy) return;
    setBusy(true);
    try {
      await toggleWishlist(productId);
    } finally {
      setBusy(false);
    }
  }

  if (variant === "button") {
    return (
      <button
        type="button"
        onClick={handleClick}
        disabled={busy}
        aria-pressed={saved}
        data-testid={`wishlist-toggle-${productSlug}`}
        className={`flex w-full items-center justify-center gap-2 border py-3 text-xs font-medium uppercase tracking-[0.16em] transition-colors ${
          saved
            ? "border-[#111111] bg-[#EAE8E2]/60 text-[#111111]"
            : "border-[#252522]/30 bg-transparent text-[#252522] hover:border-[#111111] hover:text-[#111111]"
        } ${className}`}
      >
        <Heart
          className={`h-3.5 w-3.5 stroke-[1.6] ${
            saved ? "fill-[#111111] text-[#111111]" : ""
          }`}
        />
        <span>{saved ? "Saved in Wishlist" : "Save to Wishlist"}</span>
      </button>
    );
  }

  return (
    <button
      type="button"
      onClick={handleClick}
      disabled={busy}
      aria-pressed={saved}
      aria-label={saved ? `Remove ${productName} from wishlist` : `Save ${productName} to wishlist`}
      data-testid={`wishlist-card-toggle-${productSlug}`}
      className={`flex h-8 w-8 items-center justify-center border border-[#252522]/15 bg-[#F7F6F3]/92 text-[#252522] transition-colors hover:border-[#111111] hover:text-[#111111] ${className}`}
    >
      <Heart
        className={`h-3.5 w-3.5 stroke-[1.6] ${
          saved ? "fill-[#111111] text-[#111111]" : ""
        }`}
      />
    </button>
  );
}
