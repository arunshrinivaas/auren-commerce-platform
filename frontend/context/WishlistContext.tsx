"use client";

import React, {
  createContext,
  useCallback,
  useEffect,
  useMemo,
  useState,
} from "react";

import { commerceApi } from "@/lib/api-client";
import type { SavedCollection, WishlistState } from "@/types/commerce";

interface WishlistContextValue {
  state: WishlistState | null;
  loading: boolean;
  error: string | null;
  count: number;
  collections: SavedCollection[];
  savedProductIds: Set<string>;
  isSaved: (productId: string) => boolean;
  isInCollection: (collectionId: string, productId: string) => boolean;
  refreshWishlist: () => Promise<void>;
  toggleWishlist: (productId: string) => Promise<void>;
  createCollection: (name: string) => Promise<SavedCollection>;
  renameCollection: (collectionId: string, name: string) => Promise<void>;
  deleteCollection: (collectionId: string) => Promise<void>;
  addToCollection: (collectionId: string, productId: string) => Promise<void>;
  removeFromCollection: (collectionId: string, productId: string) => Promise<void>;
  mergeWishlist: () => Promise<void>;
}

export const WishlistContext = createContext<WishlistContextValue | null>(null);

export function WishlistProvider({ children }: { children: React.ReactNode }) {
  const [state, setState] = useState<WishlistState | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const refreshWishlist = useCallback(async () => {
    setError(null);
    try {
      const next = await commerceApi.getWishlist();
      setState(next);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load wishlist."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    commerceApi
      .getWishlist()
      .then((next) => {
        if (active) {
          setState(next);
          setError(null);
        }
      })
      .catch((err) => {
        if (active) {
          setError(
            err instanceof Error ? err.message : "Unable to load wishlist."
          );
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const handleAuthChange = () => {
      void refreshWishlist();
    };
    window.addEventListener("auren:auth-changed", handleAuthChange);
    return () => {
      window.removeEventListener("auren:auth-changed", handleAuthChange);
    };
  }, [refreshWishlist]);

  const savedProductIds = useMemo(
    () => new Set(state?.saved_product_ids ?? []),
    [state]
  );

  const defaultSavedIds = useMemo(() => {
    const def = state?.collections.find((c) => c.is_default);
    return new Set(def?.items.map((i) => i.product_id) ?? []);
  }, [state]);

  const isSaved = useCallback(
    (productId: string) => savedProductIds.has(productId),
    [savedProductIds]
  );

  const isInCollection = useCallback(
    (collectionId: string, productId: string) => {
      const col = state?.collections.find((c) => c.id === collectionId);
      return Boolean(col?.items.some((i) => i.product_id === productId));
    },
    [state]
  );

  const toggleWishlist = useCallback(
    async (productId: string) => {
      setError(null);
      try {
        const currentlyInDefault = defaultSavedIds.has(productId);
        const next = currentlyInDefault
          ? await commerceApi.removeFromWishlist(productId)
          : await commerceApi.addToWishlist(productId);
        setState(next);
      } catch (err) {
        const msg =
          err instanceof Error ? err.message : "Unable to update wishlist.";
        setError(msg);
        throw err;
      }
    },
    [defaultSavedIds]
  );

  const createCollection = useCallback(
    async (name: string) => {
      setError(null);
      const created = await commerceApi.createSavedCollection(name);
      await refreshWishlist();
      return created;
    },
    [refreshWishlist]
  );

  const renameCollection = useCallback(
    async (collectionId: string, name: string) => {
      setError(null);
      await commerceApi.renameSavedCollection(collectionId, name);
      await refreshWishlist();
    },
    [refreshWishlist]
  );

  const deleteCollection = useCallback(async (collectionId: string) => {
    setError(null);
    const next = await commerceApi.deleteSavedCollection(collectionId);
    setState(next);
  }, []);

  const addToCollection = useCallback(
    async (collectionId: string, productId: string) => {
      setError(null);
      const next = await commerceApi.addToSavedCollection(
        collectionId,
        productId
      );
      setState(next);
    },
    []
  );

  const removeFromCollection = useCallback(
    async (collectionId: string, productId: string) => {
      setError(null);
      const next = await commerceApi.removeFromSavedCollection(
        collectionId,
        productId
      );
      setState(next);
    },
    []
  );

  const mergeWishlist = useCallback(async () => {
    setError(null);
    const res = await commerceApi.mergeWishlist();
    setState(res.state);
  }, []);

  const value = useMemo<WishlistContextValue>(
    () => ({
      state,
      loading,
      error,
      count: state?.distinct_product_count ?? 0,
      collections: state?.collections ?? [],
      savedProductIds,
      isSaved,
      isInCollection,
      refreshWishlist,
      toggleWishlist,
      createCollection,
      renameCollection,
      deleteCollection,
      addToCollection,
      removeFromCollection,
      mergeWishlist,
    }),
    [
      state,
      loading,
      error,
      savedProductIds,
      isSaved,
      isInCollection,
      refreshWishlist,
      toggleWishlist,
      createCollection,
      renameCollection,
      deleteCollection,
      addToCollection,
      removeFromCollection,
      mergeWishlist,
    ]
  );

  return (
    <WishlistContext.Provider value={value}>
      {children}
    </WishlistContext.Provider>
  );
}
