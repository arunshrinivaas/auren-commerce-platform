"use client";

import React, {
  createContext,
  useCallback,
  useEffect,
  useMemo,
  useState,
} from "react";

import { commerceApi } from "@/lib/api-client";
import type { ComparisonState, RecentlyViewedState } from "@/types/commerce";

interface DiscoveryContextValue {
  recentlyViewed: RecentlyViewedState | null;
  comparison: ComparisonState | null;
  loading: boolean;
  error: string | null;
  isCompared: (productId: string) => boolean;
  recordView: (productId: string) => Promise<void>;
  removeViewed: (productId: string) => Promise<void>;
  clearViewed: () => Promise<void>;
  toggleCompare: (productId: string) => Promise<void>;
  removeCompare: (productId: string) => Promise<void>;
  clearCompare: () => Promise<void>;
  refreshDiscovery: () => Promise<void>;
}

export const DiscoveryContext = createContext<DiscoveryContextValue | null>(
  null
);

export function DiscoveryProvider({
  children,
}: {
  children: React.ReactNode;
}) {
  const [recentlyViewed, setRecentlyViewed] =
    useState<RecentlyViewedState | null>(null);
  const [comparison, setComparison] = useState<ComparisonState | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const refreshDiscovery = useCallback(async () => {
    setError(null);
    try {
      const [rv, cmp] = await Promise.all([
        commerceApi.getRecentlyViewed(),
        commerceApi.getComparison(),
      ]);
      setRecentlyViewed(rv);
      setComparison(cmp);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load discovery state."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    Promise.all([
      commerceApi.getRecentlyViewed(),
      commerceApi.getComparison(),
    ])
      .then(([rv, cmp]) => {
        if (active) {
          setRecentlyViewed(rv);
          setComparison(cmp);
          setError(null);
        }
      })
      .catch((err) => {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load discovery state."
          );
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const handleAuthChange = () => {
      void refreshDiscovery();
    };
    window.addEventListener("auren:auth-changed", handleAuthChange);
    return () => {
      window.removeEventListener("auren:auth-changed", handleAuthChange);
    };
  }, [refreshDiscovery]);

  const comparedIds = useMemo(
    () => new Set(comparison?.items.map((i) => i.product_id) ?? []),
    [comparison]
  );

  const isCompared = useCallback(
    (productId: string) => comparedIds.has(productId),
    [comparedIds]
  );

  const recordView = useCallback(async (productId: string) => {
    try {
      const next = await commerceApi.recordRecentlyViewed(productId);
      setRecentlyViewed(next);
    } catch {
      // Do not interrupt PDP browsing if view tracking fails silently
    }
  }, []);

  const removeViewed = useCallback(async (productId: string) => {
    setError(null);
    const next = await commerceApi.removeRecentlyViewed(productId);
    setRecentlyViewed(next);
  }, []);

  const clearViewed = useCallback(async () => {
    setError(null);
    const next = await commerceApi.clearRecentlyViewed();
    setRecentlyViewed(next);
  }, []);

  const toggleCompare = useCallback(
    async (productId: string) => {
      setError(null);
      try {
        const next = comparedIds.has(productId)
          ? await commerceApi.removeFromComparison(productId)
          : await commerceApi.addToComparison(productId);
        setComparison(next);
      } catch (err) {
        const msg =
          err instanceof Error
            ? err.message
            : "Unable to update comparison.";
        setError(msg);
        throw err;
      }
    },
    [comparedIds]
  );

  const removeCompare = useCallback(async (productId: string) => {
    setError(null);
    const next = await commerceApi.removeFromComparison(productId);
    setComparison(next);
  }, []);

  const clearCompare = useCallback(async () => {
    setError(null);
    const next = await commerceApi.clearComparison();
    setComparison(next);
  }, []);

  const value = useMemo<DiscoveryContextValue>(
    () => ({
      recentlyViewed,
      comparison,
      loading,
      error,
      isCompared,
      recordView,
      removeViewed,
      clearViewed,
      toggleCompare,
      removeCompare,
      clearCompare,
      refreshDiscovery,
    }),
    [
      recentlyViewed,
      comparison,
      loading,
      error,
      isCompared,
      recordView,
      removeViewed,
      clearViewed,
      toggleCompare,
      removeCompare,
      clearCompare,
      refreshDiscovery,
    ]
  );

  return (
    <DiscoveryContext.Provider value={value}>
      {children}
    </DiscoveryContext.Provider>
  );
}
