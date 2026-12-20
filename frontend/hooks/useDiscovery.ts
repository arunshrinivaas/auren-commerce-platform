"use client";

import { useContext } from "react";

import { DiscoveryContext } from "@/context/DiscoveryContext";

export function useDiscovery() {
  const ctx = useContext(DiscoveryContext);
  if (!ctx) {
    throw new Error("useDiscovery must be used within a DiscoveryProvider");
  }
  return ctx;
}
