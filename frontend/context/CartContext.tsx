"use client";

import React, {
  createContext,
  useCallback,
  useEffect,
  useMemo,
  useState,
} from "react";

import { commerceApi } from "@/lib/api-client";
import type { Cart } from "@/types/commerce";

interface CartContextValue {
  cart: Cart | null;
  isLoading: boolean;
  isMutating: boolean;
  error: string | null;
  isDrawerOpen: boolean;
  openDrawer: () => void;
  closeDrawer: () => void;
  clearError: () => void;
  refreshCart: () => Promise<void>;
  addItem: (variantId: string, quantity: number) => Promise<boolean>;
  addConfiguredItem: (configurationId: string, quantity: number) => Promise<boolean>;
  updateItem: (itemId: string, quantity: number) => Promise<void>;
  removeItem: (itemId: string) => Promise<void>;
}

export const CartContext = createContext<CartContextValue | null>(null);

export function CartProvider({ children }: { children: React.ReactNode }) {
  const [cart, setCart] = useState<Cart | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [isMutating, setIsMutating] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [isDrawerOpen, setIsDrawerOpen] = useState<boolean>(false);

  const refreshCart = useCallback(async () => {
    try {
      setIsLoading(true);
      const data = await commerceApi.getCart();
      setCart(data);
      setError(null);
    } catch {
      // Backend might be unreachable during static checks; keep graceful state.
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    commerceApi
      .getCart()
      .then((data) => {
        if (active) {
          setCart(data);
          setError(null);
        }
      })
      .catch(() => {
        // Backend might be unreachable during static checks; keep graceful state.
      })
      .finally(() => {
        if (active) setIsLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const addItem = useCallback(async (variantId: string, quantity: number) => {
    try {
      setIsMutating(true);
      setError(null);
      const updated = await commerceApi.addCartItem(variantId, quantity);
      setCart(updated);
      setIsDrawerOpen(true);
      return true;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to add item to bag.");
      return false;
    } finally {
      setIsMutating(false);
    }
  }, []);

  const addConfiguredItem = useCallback(async (configurationId: string, quantity: number) => {
    try {
      setIsMutating(true);
      setError(null);
      const updated = await commerceApi.addConfiguredCartItem(configurationId, quantity);
      setCart(updated);
      setIsDrawerOpen(true);
      return true;
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to add configured item to bag."
      );
      return false;
    } finally {
      setIsMutating(false);
    }
  }, []);

  const updateItem = useCallback(async (itemId: string, quantity: number) => {
    try {
      setIsMutating(true);
      setError(null);
      const updated = await commerceApi.updateCartItem(itemId, quantity);
      setCart(updated);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to update bag quantity."
      );
    } finally {
      setIsMutating(false);
    }
  }, []);

  const removeItem = useCallback(async (itemId: string) => {
    try {
      setIsMutating(true);
      setError(null);
      const updated = await commerceApi.removeCartItem(itemId);
      setCart(updated);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to remove item from bag."
      );
    } finally {
      setIsMutating(false);
    }
  }, []);

  const value = useMemo<CartContextValue>(
    () => ({
      cart,
      isLoading,
      isMutating,
      error,
      isDrawerOpen,
      openDrawer: () => setIsDrawerOpen(true),
      closeDrawer: () => setIsDrawerOpen(false),
      clearError: () => setError(null),
      refreshCart,
      addItem,
      addConfiguredItem,
      updateItem,
      removeItem,
    }),
    [
      cart,
      isLoading,
      isMutating,
      error,
      isDrawerOpen,
      refreshCart,
      addItem,
      addConfiguredItem,
      updateItem,
      removeItem,
    ]
  );

  return <CartContext.Provider value={value}>{children}</CartContext.Provider>;
}
