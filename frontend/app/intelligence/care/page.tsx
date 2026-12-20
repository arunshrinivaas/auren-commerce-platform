import type { Metadata } from "next";
import React from "react";

import { PostPurchaseCareWorkspace } from "@/components/intelligence/PostPurchaseCareWorkspace";

export const metadata: Metadata = {
  title: "Post-Purchase Care | AUREN Intelligence",
  description:
    "Verified garment care instructions, product-specific maintenance guidance, and customer-consented care reminders.",
};

export default function PostPurchaseCarePage() {
  return <PostPurchaseCareWorkspace />;
}
