import type { Metadata } from "next";
import React from "react";

import { WishlistPageClient } from "@/components/wishlist/WishlistPageClient";

export const metadata: Metadata = {
  title: "Wishlist & Saved Collections — AUREN",
  description: "Your saved AUREN pieces and personal wardrobe collections.",
};

export default function WishlistPage() {
  return <WishlistPageClient />;
}
