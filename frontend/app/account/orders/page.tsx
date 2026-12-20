import type { Metadata } from "next";
import React from "react";

import { PostPurchaseCareWorkspace } from "@/components/intelligence/PostPurchaseCareWorkspace";

export const metadata: Metadata = {
  title: "Orders & Garment Care | AUREN Account",
  description:
    "View your AUREN purchases, verified garment care instructions, care history, and consented care reminders.",
};

export default function AccountOrdersCarePage() {
  return <PostPurchaseCareWorkspace />;
}
