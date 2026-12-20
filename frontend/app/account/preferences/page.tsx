import type { Metadata } from "next";
import React from "react";

import { PersonalisationPreferencesManager } from "@/components/account/PersonalisationPreferencesManager";

export const metadata: Metadata = {
  title: "Style Preferences & Privacy | AUREN Account",
  description:
    "Manage your explicit style preferences, personalisation consent, and behavioural history controls.",
};

export default function AccountPreferencesPage() {
  return <PersonalisationPreferencesManager />;
}
