"use client";

import { Heart, Menu, MoreVertical, Search, ShoppingBag, User, X } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import React, { useEffect, useMemo, useRef, useState } from "react";

import { useCart } from "@/hooks/useCart";
import { useWishlist } from "@/hooks/useWishlist";
import { commerceApi } from "@/lib/api-client";
import { formatINR } from "@/lib/format";
import { getProductPrimaryImage } from "@/lib/media-assets";
import type { Category, ProductListItem } from "@/types/commerce";
import styles from "./Header.module.css";

const NAV_LINKS = [
  { href: "/new-arrivals", label: "New Arrivals", hideClass: "" },
  { href: "/shop?department=clothing", label: "Clothing", hideClass: "" },
  { href: "/shop?department=footwear", label: "Footwear", hideClass: "" },
  { href: "/shop?department=accessories", label: "Accessories", hideClass: styles.navHideBelow1024, overflowClass: styles.overflowShowBelow1024 },
  { href: "/form", label: "Form", hideClass: styles.navHideBelow1180, overflowClass: styles.overflowShowBelow1180 },
  { href: "/shop?department=rituals", label: "Rituals", hideClass: styles.navHideBelow1260, overflowClass: styles.overflowShowBelow1260 },
];

export function Header() {
  const { cart, openDrawer } = useCart();
  const { count: wishlistCount } = useWishlist();
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [overflowOpen, setOverflowOpen] = useState(false);
  const overflowRef = useRef<HTMLDivElement | null>(null);
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchLoading, setSearchLoading] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);
  const [productResults, setProductResults] = useState<ProductListItem[]>([]);
  const [allCategories, setAllCategories] = useState<Category[]>([]);
  const [activeIndex, setActiveIndex] = useState(-1);
  const searchSeqRef = useRef(0);
  const categoriesLoadedRef = useRef(false);

  const itemCount = cart?.item_count ?? 0;

  useEffect(() => {
    function handleOutside(e: MouseEvent) {
      if (overflowRef.current && !overflowRef.current.contains(e.target as Node)) {
        setOverflowOpen(false);
      }
    }
    function handleEsc(e: KeyboardEvent) {
      if (e.key === "Escape") setOverflowOpen(false);
    }
    document.addEventListener("mousedown", handleOutside);
    document.addEventListener("keydown", handleEsc);
    return () => {
      document.removeEventListener("mousedown", handleOutside);
      document.removeEventListener("keydown", handleEsc);
    };
  }, []);

  const trimmedQuery = searchQuery.trim();
  const matchingCategories = useMemo(() => {
    if (trimmedQuery.length < 2) return [];
    const lower = trimmedQuery.toLowerCase();
    return allCategories
      .filter(
        (c) =>
          c.name.toLowerCase().includes(lower) ||
          c.slug.toLowerCase().includes(lower)
      )
      .slice(0, 3);
  }, [allCategories, trimmedQuery]);

  const flatSuggestions = useMemo(() => {
    if (trimmedQuery.length < 2) return [];
    const items: Array<{ href: string; key: string }> = [
      ...matchingCategories.map((c) => ({
        href: `/category/${c.slug}`,
        key: `cat-${c.id}`,
      })),
      ...productResults.map((p) => ({
        href: `/products/${p.slug}`,
        key: `prod-${p.id}`,
      })),
    ];
    if (items.length > 0) {
      items.push({
        href: `/shop?q=${encodeURIComponent(trimmedQuery)}`,
        key: "view-all",
      });
    }
    return items;
  }, [matchingCategories, productResults, trimmedQuery]);

  useEffect(() => {
    if (!searchOpen || trimmedQuery.length < 2) {
      return;
    }

    const seq = ++searchSeqRef.current;
    const controller = new AbortController();

    const timer = window.setTimeout(async () => {
      setSearchLoading(true);
      setSearchError(null);
      try {
        const qs = new URLSearchParams({ q: trimmedQuery, page_size: "5" });
        const productsPromise = commerceApi.getProducts(qs, {
          signal: controller.signal,
        });
        const categoriesPromise = categoriesLoadedRef.current
          ? Promise.resolve(allCategories)
          : commerceApi.getCategories(undefined, { signal: controller.signal });

        const [prodRes, catsRes] = await Promise.all([
          productsPromise,
          categoriesPromise,
        ]);
        if (seq !== searchSeqRef.current || controller.signal.aborted) return;

        if (!categoriesLoadedRef.current) {
          categoriesLoadedRef.current = true;
          setAllCategories(catsRes);
        }
        setProductResults(prodRes.items.slice(0, 5));
        setActiveIndex(-1);
      } catch (err) {
        if (
          controller.signal.aborted ||
          (err instanceof DOMException && err.name === "AbortError")
        ) {
          return;
        }
        if (seq === searchSeqRef.current) {
          setSearchError("Unable to search catalogue right now.");
          setProductResults([]);
        }
      } finally {
        if (seq === searchSeqRef.current && !controller.signal.aborted) {
          setSearchLoading(false);
        }
      }
    }, 280);

    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [searchOpen, trimmedQuery, allCategories]);

  function closeSearch() {
    setSearchOpen(false);
    setActiveIndex(-1);
  }

  function handleSearchSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (activeIndex >= 0 && flatSuggestions[activeIndex]) {
      closeSearch();
      setMobileOpen(false);
      router.push(flatSuggestions[activeIndex].href);
      return;
    }
    const trimmed = searchQuery.trim();
    closeSearch();
    setMobileOpen(false);
    router.push(trimmed ? `/shop?q=${encodeURIComponent(trimmed)}` : "/shop");
  }

  function handleSearchKeyDown(e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === "Escape") {
      e.preventDefault();
      closeSearch();
      return;
    }
    if (flatSuggestions.length === 0) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActiveIndex((prev) => (prev + 1) % flatSuggestions.length);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActiveIndex((prev) =>
        prev <= 0 ? flatSuggestions.length - 1 : prev - 1
      );
    }
  }

  return (
    <header className="sticky top-0 z-40 border-b border-[#EAE8E2] bg-[#F7F6F3]">
      <div className={`auren-container ${styles.headerBar}`}>
        {/* Left: Mobile Menu Trigger (<768px) + Desktop Navigation (>=768px) */}
        <div className={styles.leftSlot}>
          <div className="flex items-center md:hidden">
            <button
              type="button"
              onClick={() => setMobileOpen((prev) => !prev)}
              aria-label={mobileOpen ? "Close navigation menu" : "Open navigation menu"}
              className="-ml-1.5 flex h-10 w-10 items-center justify-center text-[#252522] hover:text-[#111111]"
            >
              {mobileOpen ? <X className="h-5 w-5 stroke-[1.5]" /> : <Menu className="h-5 w-5 stroke-[1.5]" />}
            </button>
          </div>

          <nav aria-label="Primary" className={styles.desktopNav}>
            {NAV_LINKS.map((link) => (
              <Link
                key={link.href}
                href={link.href}
                className={`${styles.navLink} ${link.hideClass}`}
              >
                {link.label}
              </Link>
            ))}
          </nav>
        </div>

        {/* Center Wordmark */}
        <Link
          href="/"
          className="justify-self-center text-base sm:text-lg font-semibold tracking-[0.28em] text-[#111111] uppercase whitespace-nowrap"
        >
          AUREN
        </Link>

        {/* Right Utilities */}
        <div className={styles.rightUtilities}>
          <button
            type="button"
            onClick={() => setSearchOpen((prev) => !prev)}
            aria-label="Toggle product search"
            className="flex items-center gap-1.5 whitespace-nowrap text-xs font-medium uppercase tracking-[0.14em] text-[#252522] transition-colors hover:text-[#111111]"
          >
            <Search className="h-4 w-4 stroke-[1.5]" />
            <span className="hidden lg:inline">Search</span>
          </button>

          <Link
            href="/account"
            aria-label="Customer account"
            className="hidden sm:flex items-center gap-1.5 whitespace-nowrap text-xs font-medium uppercase tracking-[0.14em] text-[#252522] transition-colors hover:text-[#111111]"
          >
            <User className="h-4 w-4 stroke-[1.5]" />
            <span className="hidden lg:inline">Account</span>
          </Link>

          <Link
            href="/wishlist"
            aria-label={`Wishlist with ${wishlistCount} saved items`}
            data-testid="header-wishlist-link"
            className="flex items-center gap-1 whitespace-nowrap text-xs font-medium uppercase tracking-[0.14em] text-[#252522] transition-colors hover:text-[#111111]"
          >
            <Heart className="h-4 w-4 stroke-[1.5]" />
            <span className="hidden lg:inline">Saved</span>
            <span data-testid="header-wishlist-count">({wishlistCount})</span>
          </Link>

          <button
            type="button"
            onClick={openDrawer}
            aria-label={`Shopping bag with ${itemCount} items`}
            className="flex items-center gap-1 whitespace-nowrap text-xs font-medium uppercase tracking-[0.14em] text-[#111111] transition-colors hover:text-[#792F36]"
          >
            <ShoppingBag className="h-4 w-4 stroke-[1.5]" />
            <span className="hidden lg:inline">Bag</span>
            <span>({itemCount})</span>
          </button>

          {/* Right-side Three-Dot Overflow Menu */}
          <div className="relative" ref={overflowRef}>
            <button
              type="button"
              data-testid="header-overflow-menu-btn"
              aria-label="More intelligence and studio options"
              aria-haspopup="menu"
              aria-expanded={overflowOpen}
              onClick={() => setOverflowOpen((prev) => !prev)}
              className="flex h-8 w-7 sm:h-9 sm:w-9 items-center justify-center text-[#252522] transition-colors hover:text-[#111111]"
            >
              <MoreVertical className="h-4 w-4 stroke-[1.6]" />
            </button>

            {overflowOpen ? (
              <div
                role="menu"
                data-testid="header-overflow-menu"
                className="absolute right-0 top-full mt-2 w-56 border border-[#EAE8E2] bg-[#F7F6F3] py-2 shadow-sm z-50"
              >
                <p className="px-4 py-1 text-[10px] font-medium uppercase tracking-[0.16em] text-[#888780]">
                  AUREN Studio
                </p>
                <Link
                  role="menuitem"
                  href="/intelligence/tryon"
                  onClick={() => setOverflowOpen(false)}
                  className="block px-4 py-2 text-xs font-medium uppercase tracking-[0.12em] text-[#111111] hover:bg-[#EAE8E2]/60"
                >
                  3D Virtual Try-On
                </Link>
                <Link
                  role="menuitem"
                  href="/intelligence/wardrobe"
                  onClick={() => setOverflowOpen(false)}
                  className="block px-4 py-2 text-xs font-medium uppercase tracking-[0.12em] text-[#111111] hover:bg-[#EAE8E2]/60"
                >
                  Digital Wardrobe
                </Link>
                <Link
                  role="menuitem"
                  href="/intelligence/stylist"
                  onClick={() => setOverflowOpen(false)}
                  className="block px-4 py-2 text-xs uppercase tracking-[0.12em] text-[#252522] hover:bg-[#EAE8E2]/60"
                >
                  Personal Stylist
                </Link>
                <Link
                  role="menuitem"
                  href="/account"
                  onClick={() => setOverflowOpen(false)}
                  className="block px-4 py-2 text-xs uppercase tracking-[0.12em] text-[#252522] hover:bg-[#EAE8E2]/60"
                >
                  Profile &amp; Fit
                </Link>

                {NAV_LINKS.filter((l) => l.overflowClass).map((l) => (
                  <Link
                    key={`ov-${l.href}`}
                    role="menuitem"
                    href={l.href}
                    onClick={() => setOverflowOpen(false)}
                    className={`border-t border-[#EAE8E2] px-4 py-2 text-xs uppercase tracking-[0.12em] text-[#252522] hover:bg-[#EAE8E2]/60 ${l.overflowClass}`}
                  >
                    {l.label}
                  </Link>
                ))}
              </div>
            ) : null}
          </div>
        </div>
      </div>

      {/* Expandable Minimal Search Bar + Live Autocomplete */}
      {searchOpen ? (
        <div className="border-t border-[#EAE8E2] bg-[#F7F6F3] px-4 py-3 sm:px-8">
          <div className="mx-auto max-w-2xl">
            <form
              onSubmit={handleSearchSubmit}
              className="flex items-center gap-3 border-b border-[#252522]/30 pb-1.5"
            >
              <Search className="h-4 w-4 shrink-0 text-[#888780] stroke-[1.5]" />
              <input
                type="search"
                role="combobox"
                aria-autocomplete="list"
                value={searchQuery}
                onChange={(e) => {
                  const val = e.target.value;
                  setSearchQuery(val);
                  setActiveIndex(-1);
                  if (val.trim().length < 2) {
                    setProductResults([]);
                    setSearchLoading(false);
                    setSearchError(null);
                  }
                }}
                onKeyDown={handleSearchKeyDown}
                placeholder="Search garments, fabrics, or silhouettes..."
                aria-label="Search garments"
                aria-expanded={trimmedQuery.length >= 2}
                aria-controls="header-search-listbox"
                data-testid="header-search-input"
                autoFocus
                className="w-full bg-transparent text-sm text-[#252522] placeholder:text-[#888780] focus:outline-none"
              />
              <button
                type="submit"
                className="text-xs font-medium uppercase tracking-[0.14em] text-[#111111] hover:text-[#792F36]"
              >
                Search
              </button>
            </form>

            {trimmedQuery.length >= 2 ? (
              <div
                id="header-search-listbox"
                role="listbox"
                data-testid="header-search-dropdown"
                className="mt-2 max-h-[70vh] overflow-y-auto border border-[#EAE8E2] bg-[#F7F6F3] divide-y divide-[#EAE8E2]"
              >
                {searchLoading ? (
                  <p className="px-4 py-3 text-xs uppercase tracking-[0.14em] text-[#888780]">
                    Searching catalogue...
                  </p>
                ) : searchError ? (
                  <p role="alert" className="px-4 py-3 text-xs text-[#792F36]">
                    {searchError}
                  </p>
                ) : matchingCategories.length === 0 && productResults.length === 0 ? (
                  <p className="px-4 py-3 text-xs text-[#888780]">
                    No matching pieces found for &ldquo;{trimmedQuery}&rdquo;.
                  </p>
                ) : (
                  <>
                    {matchingCategories.length > 0 ? (
                      <div className="px-4 py-2.5">
                        <p className="text-[10px] uppercase tracking-[0.16em] text-[#888780]">
                          Categories
                        </p>
                        <div className="mt-1.5 flex flex-wrap gap-2">
                          {matchingCategories.map((cat, idx) => (
                            <Link
                              key={cat.id}
                              href={`/category/${cat.slug}`}
                              onClick={closeSearch}
                              className={`border px-2.5 py-1 text-xs uppercase tracking-[0.12em] ${
                                activeIndex === idx
                                  ? "border-[#111111] bg-[#111111] text-[#F7F6F3]"
                                  : "border-[#252522]/25 text-[#252522] hover:border-[#111111]"
                              }`}
                            >
                              {cat.name}
                            </Link>
                          ))}
                        </div>
                      </div>
                    ) : null}

                    {productResults.map((prod, idx) => {
                      const flatIdx = matchingCategories.length + idx;
                      const thumb = prod.is_coming_soon
                        ? (prod.primary_image?.image_path ?? null)
                        : getProductPrimaryImage(
                            prod.slug,
                            prod.primary_image?.image_path
                          );
                      const availabilityLabel = prod.is_purchasable
                        ? "Ready to Ship"
                        : "By Enquiry";
                      return (
                        <Link
                          key={prod.id}
                          href={`/products/${prod.slug}`}
                          role="option"
                          aria-selected={activeIndex === flatIdx}
                          onClick={closeSearch}
                          data-testid={`search-suggestion-${prod.slug}`}
                          className={`flex items-center justify-between gap-3 px-4 py-2.5 transition-colors ${
                            activeIndex === flatIdx
                              ? "bg-[#EAE8E2]"
                              : "hover:bg-[#EAE8E2]/60"
                          }`}
                        >
                          <div className="flex min-w-0 items-center gap-3">
                            {thumb ? (
                              // eslint-disable-next-line @next/next/no-img-element
                              <img
                                src={thumb}
                                alt={prod.name}
                                className="h-12 w-9 shrink-0 object-cover bg-[#EAE8E2]"
                              />
                            ) : (
                              <div className="h-12 w-9 shrink-0 bg-[#EAE8E2]" />
                            )}
                            <div className="min-w-0">
                              <p className="truncate text-xs font-medium text-[#111111]">
                                {prod.name}
                              </p>
                              <p className="text-[10px] uppercase tracking-[0.14em] text-[#888780]">
                                {availabilityLabel}
                              </p>
                            </div>
                          </div>
                          <span className="shrink-0 text-xs text-[#252522]">
                            {formatINR(prod.price_paise)}
                          </span>
                        </Link>
                      );
                    })}

                    <Link
                      href={`/shop?q=${encodeURIComponent(trimmedQuery)}`}
                      onClick={closeSearch}
                      data-testid="search-view-all-link"
                      className={`block px-4 py-2.5 text-center text-[11px] font-medium uppercase tracking-[0.16em] text-[#111111] ${
                        activeIndex === flatSuggestions.length - 1
                          ? "bg-[#EAE8E2]"
                          : "hover:bg-[#EAE8E2]/60"
                      }`}
                    >
                      View all results for &ldquo;{trimmedQuery}&rdquo;
                    </Link>
                  </>
                )}
              </div>
            ) : null}
          </div>
        </div>
      ) : null}

      {/* Mobile Navigation Drawer */}
      {mobileOpen ? (
        <nav
          aria-label="Mobile Primary"
          className="border-t border-[#EAE8E2] bg-[#F7F6F3] px-4 py-5 md:hidden"
        >
          <ul className="space-y-4">
            {NAV_LINKS.map((link) => (
              <li key={link.href}>
                <Link
                  href={link.href}
                  onClick={() => setMobileOpen(false)}
                  className="block text-sm font-medium uppercase tracking-[0.14em] text-[#252522]"
                >
                  {link.label}
                </Link>
              </li>
            ))}
            <li className="pt-2 border-t border-[#EAE8E2]">
              <Link
                href="/intelligence/tryon"
                onClick={() => setMobileOpen(false)}
                className="block text-xs font-medium uppercase tracking-[0.14em] text-[#111111]"
              >
                3D Virtual Try-On
              </Link>
            </li>
            <li>
              <Link
                href="/intelligence/wardrobe"
                onClick={() => setMobileOpen(false)}
                className="block text-xs font-medium uppercase tracking-[0.14em] text-[#111111]"
              >
                Digital Wardrobe
              </Link>
            </li>
            <li className="pt-2 border-t border-[#EAE8E2]">
              <Link
                href="/account"
                onClick={() => setMobileOpen(false)}
                className="block text-xs uppercase tracking-[0.14em] text-[#252522]"
              >
                Account
              </Link>
            </li>
            <li>
              <Link
                href="/wishlist"
                onClick={() => setMobileOpen(false)}
                className="block text-xs uppercase tracking-[0.14em] text-[#252522]"
              >
                Saved Wishlist ({wishlistCount})
              </Link>
            </li>
            <li>
              <Link
                href="/concierge"
                onClick={() => setMobileOpen(false)}
                className="block text-xs uppercase tracking-[0.14em] text-[#252522]"
              >
                AUREN Concierge
              </Link>
            </li>
            <li>
              <Link
                href="/contact"
                onClick={() => setMobileOpen(false)}
                className="block text-xs uppercase tracking-[0.14em] text-[#888780]"
              >
                Client Services
              </Link>
            </li>
          </ul>
        </nav>
      ) : null}
    </header>
  );
}
