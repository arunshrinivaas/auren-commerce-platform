"use client";

import { FolderPlus, Heart, Pencil, Trash2, X } from "lucide-react";
import Link from "next/link";
import React, { useMemo, useState } from "react";

import { CompleteTheLook } from "@/components/intelligence/native/CompleteTheLook";
import { QuickAddToBagControl } from "@/components/product/QuickAddToBagControl";
import { EditorialSkeleton } from "@/components/shared/EditorialSkeleton";
import { MediaFrame } from "@/components/shared/MediaFrame";
import { useWishlist } from "@/hooks/useWishlist";
import { formatINR } from "@/lib/format";
import { getProductPrimaryImage } from "@/lib/media-assets";

export function WishlistPageClient() {
  const {
    state,
    loading,
    error,
    collections,
    refreshWishlist,
    createCollection,
    renameCollection,
    deleteCollection,
    addToCollection,
    removeFromCollection,
  } = useWishlist();

  const [activeCollectionId, setActiveCollectionId] = useState<string | null>(null);
  const [newCollectionName, setNewCollectionName] = useState("");
  const [creating, setCreating] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [renamingId, setRenamingId] = useState<string | null>(null);
  const [renameValue, setRenameValue] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);

  const activeCollection = useMemo(() => {
    if (!collections.length) return null;
    if (activeCollectionId) {
      const found = collections.find((c) => c.id === activeCollectionId);
      if (found) return found;
    }
    return collections.find((c) => c.is_default) ?? collections[0];
  }, [collections, activeCollectionId]);

  const otherCollections = useMemo(
    () =>
      collections.filter((c) => c.id !== activeCollection?.id),
    [collections, activeCollection]
  );

  async function handleCreateCollection(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = newCollectionName.trim();
    if (!trimmed) return;
    setCreating(true);
    setActionError(null);
    try {
      const created = await createCollection(trimmed);
      setNewCollectionName("");
      setActiveCollectionId(created.id);
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Unable to create collection."
      );
    } finally {
      setCreating(false);
    }
  }

  async function handleRenameSubmit(e: React.FormEvent, collectionId: string) {
    e.preventDefault();
    const trimmed = renameValue.trim();
    if (!trimmed) return;
    setActionError(null);
    setBusyId(collectionId);
    try {
      await renameCollection(collectionId, trimmed);
      setRenamingId(null);
      setRenameValue("");
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Unable to rename collection."
      );
    } finally {
      setBusyId(null);
    }
  }

  async function handleDeleteCollection(collectionId: string) {
    setActionError(null);
    setBusyId(collectionId);
    try {
      await deleteCollection(collectionId);
      if (activeCollectionId === collectionId) {
        setActiveCollectionId(null);
      }
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Unable to delete collection."
      );
    } finally {
      setBusyId(null);
    }
  }

  async function handleRemoveItem(collectionId: string, productId: string) {
    setActionError(null);
    setBusyId(`${collectionId}:${productId}`);
    try {
      await removeFromCollection(collectionId, productId);
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Unable to remove item."
      );
    } finally {
      setBusyId(null);
    }
  }

  async function handleCopyToCollection(targetCollectionId: string, productId: string) {
    if (!targetCollectionId) return;
    setActionError(null);
    setBusyId(`copy:${targetCollectionId}:${productId}`);
    try {
      await addToCollection(targetCollectionId, productId);
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Unable to save to collection."
      );
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="auren-container auren-page-py">
      {/* Header */}
      <div className="flex flex-col gap-4 border-b border-[#EAE8E2] pb-6 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
            Curated Selection
          </p>
          <h1 className="mt-2 auren-h1 font-medium text-[#111111]">
            Wishlist &amp; Saved Collections
          </h1>
        </div>
        <p className="text-xs uppercase tracking-[0.14em] text-[#888780]">
          {state?.distinct_product_count ?? 0}{" "}
          {(state?.distinct_product_count ?? 0) === 1 ? "Saved Piece" : "Saved Pieces"} ·{" "}
          {collections.length || 1}{" "}
          {(collections.length || 1) === 1 ? "Collection" : "Collections"}
        </p>
      </div>

      {/* Guest Sync Banner */}
      {state && !state.is_authenticated ? (
        <div
          data-testid="wishlist-guest-banner"
          className="mt-6 flex flex-col gap-3 border border-[#EAE8E2] bg-[#EAE8E2]/45 px-5 py-4 sm:flex-row sm:items-center sm:justify-between"
        >
          <p className="text-xs leading-relaxed text-[#252522]">
            Saving as a guest. Sign in or create an account to keep your wishlist and collections across devices.
          </p>
          <Link
            href="/account"
            className="shrink-0 border border-[#111111] px-4 py-2 text-center text-[11px] font-medium uppercase tracking-[0.16em] text-[#111111] transition-colors hover:bg-[#111111] hover:text-[#F7F6F3]"
          >
            Sign In / Sync
          </Link>
        </div>
      ) : null}

      {error || actionError ? (
        <div
          role="alert"
          className="mt-6 flex items-center justify-between border border-[#792F36]/30 bg-[#792F36]/5 px-4 py-3 text-xs text-[#792F36]"
        >
          <span>{actionError || error}</span>
          <button
            type="button"
            onClick={() => {
              setActionError(null);
              void refreshWishlist();
            }}
            className="underline"
          >
            Retry
          </button>
        </div>
      ) : null}

      {loading ? (
        <EditorialSkeleton variant="grid" label="Loading saved pieces" />
      ) : (
        <div className="mt-8 grid grid-cols-1 gap-8 lg:grid-cols-[260px_1fr]">
          {/* Collections Sidebar */}
          <aside className="space-y-6">
            <div>
              <p className="text-[11px] font-medium uppercase tracking-[0.16em] text-[#888780]">
                Collections
              </p>
              <ul className="mt-3 space-y-1.5" data-testid="collections-list">
                {collections.length === 0 ? (
                  <li className="border border-[#111111] bg-[#EAE8E2]/45 px-3.5 py-2.5 text-xs font-medium text-[#111111]">
                    Wishlist (0)
                  </li>
                ) : (
                  collections.map((col) => {
                    const isActive = activeCollection?.id === col.id;
                    return (
                      <li key={col.id}>
                        <button
                          type="button"
                          onClick={() => setActiveCollectionId(col.id)}
                          data-testid={`collection-tab-${col.is_default ? "default" : col.name}`}
                          className={`flex w-full items-center justify-between border px-3.5 py-2.5 text-left text-xs transition-colors ${
                            isActive
                              ? "border-[#111111] bg-[#EAE8E2]/55 font-medium text-[#111111]"
                              : "border-[#EAE8E2] text-[#252522] hover:border-[#252522]/40"
                          }`}
                        >
                          <span className="truncate">{col.name}</span>
                          <span className="ml-2 text-[11px] text-[#888780]">
                            {col.item_count}
                          </span>
                        </button>
                      </li>
                    );
                  })
                )}
              </ul>
            </div>

            {/* Create Collection Form */}
            <form
              onSubmit={handleCreateCollection}
              className="border-t border-[#EAE8E2] pt-5 space-y-2.5"
            >
              <label
                htmlFor="new-collection-name"
                className="block text-[11px] font-medium uppercase tracking-[0.16em] text-[#888780]"
              >
                New Collection
              </label>
              <div className="flex gap-2">
                <input
                  id="new-collection-name"
                  data-testid="create-collection-input"
                  type="text"
                  value={newCollectionName}
                  onChange={(e) => setNewCollectionName(e.target.value)}
                  placeholder="e.g. Autumn Tailoring"
                  maxLength={80}
                  className="min-w-0 flex-1 border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111] placeholder:text-[#888780] focus:border-[#111111] focus:outline-none"
                />
                <button
                  type="submit"
                  data-testid="create-collection-submit"
                  disabled={creating || !newCollectionName.trim()}
                  aria-label="Create collection"
                  className="flex items-center justify-center border border-[#111111] bg-[#111111] px-3 py-2 text-xs uppercase tracking-[0.12em] text-[#F7F6F3] transition-colors hover:bg-[#252522] disabled:opacity-40"
                >
                  <FolderPlus className="h-4 w-4" />
                </button>
              </div>
            </form>
          </aside>

          {/* Active Collection Grid */}
          <section className="min-w-0">
            {activeCollection ? (
              <div className="mb-6 flex flex-wrap items-center justify-between gap-4 border-b border-[#EAE8E2] pb-4">
                {renamingId === activeCollection.id ? (
                  <form
                    onSubmit={(e) => handleRenameSubmit(e, activeCollection.id)}
                    className="flex items-center gap-2"
                  >
                    <input
                      type="text"
                      value={renameValue}
                      onChange={(e) => setRenameValue(e.target.value)}
                      data-testid="rename-collection-input"
                      maxLength={80}
                      autoFocus
                      className="border border-[#111111] bg-transparent px-3 py-1.5 text-sm text-[#111111] focus:outline-none"
                    />
                    <button
                      type="submit"
                      disabled={busyId === activeCollection.id}
                      className="border border-[#111111] bg-[#111111] px-3 py-1.5 text-[11px] uppercase tracking-[0.14em] text-[#F7F6F3]"
                    >
                      Save
                    </button>
                    <button
                      type="button"
                      onClick={() => setRenamingId(null)}
                      className="p-1.5 text-[#888780] hover:text-[#111111]"
                    >
                      <X className="h-4 w-4" />
                    </button>
                  </form>
                ) : (
                  <div>
                    <h2 className="text-lg font-medium text-[#111111]">
                      {activeCollection.name}
                    </h2>
                    <p className="text-xs text-[#888780]">
                      {activeCollection.item_count}{" "}
                      {activeCollection.item_count === 1 ? "item" : "items"}
                    </p>
                  </div>
                )}

                {!activeCollection.is_default && renamingId !== activeCollection.id ? (
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      data-testid="rename-collection-btn"
                      onClick={() => {
                        setRenamingId(activeCollection.id);
                        setRenameValue(activeCollection.name);
                      }}
                      className="flex items-center gap-1.5 border border-[#252522]/25 px-3 py-1.5 text-[11px] uppercase tracking-[0.12em] text-[#252522] hover:border-[#111111]"
                    >
                      <Pencil className="h-3 w-3" />
                      <span>Rename</span>
                    </button>
                    <button
                      type="button"
                      data-testid="delete-collection-btn"
                      disabled={busyId === activeCollection.id}
                      onClick={() => handleDeleteCollection(activeCollection.id)}
                      className="flex items-center gap-1.5 border border-[#792F36]/35 px-3 py-1.5 text-[11px] uppercase tracking-[0.12em] text-[#792F36] hover:bg-[#792F36]/5"
                    >
                      <Trash2 className="h-3 w-3" />
                      <span>Delete</span>
                    </button>
                  </div>
                ) : null}
              </div>
            ) : null}

            {!activeCollection || activeCollection.items.length === 0 ? (
              <div
                data-testid="wishlist-empty-state"
                className="border border-[#EAE8E2] px-6 py-16 text-center"
              >
                <Heart className="mx-auto h-6 w-6 text-[#888780] stroke-[1.25]" />
                <p className="mt-4 text-sm font-medium text-[#111111]">
                  No pieces saved in {activeCollection?.name || "Wishlist"} yet.
                </p>
                <p className="mt-1.5 text-xs text-[#888780]">
                  Save garments, footwear, or objects while browsing to curate your personal wardrobe.
                </p>
                <Link
                  href="/shop"
                  className="mt-6 inline-block border border-[#111111] bg-[#111111] px-6 py-3 text-xs font-medium uppercase tracking-[0.16em] text-[#F7F6F3] transition-colors hover:bg-[#252522]"
                >
                  Explore Catalogue
                </Link>
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 xl:grid-cols-3">
                {activeCollection.items.map((item) => {
                  const primaryImg = item.is_coming_soon
                    ? (item.primary_image_path ?? null)
                    : getProductPrimaryImage(item.slug, item.primary_image_path);

                  return (
                    <article
                      key={item.product_id}
                      data-testid={`wishlist-item-${item.slug}`}
                      className="flex flex-col border border-[#EAE8E2] bg-[#F7F6F3]"
                    >
                      <div className="relative overflow-hidden">
                        <Link href={`/products/${item.slug}`} className="block">
                          <MediaFrame
                            imagePath={primaryImg}
                            alt={item.primary_image_alt || item.name}
                            label={
                              item.is_coming_soon
                                ? item.category_name
                                : item.category_name
                            }
                            sublabel={item.name}
                            aspectClass="aspect-[3/4] max-h-[420px] w-full"
                          />
                        </Link>
                        {item.is_coming_soon || !item.in_stock ? (
                          <span className="pointer-events-none absolute top-3 right-3 border border-[#252522]/20 bg-[#F7F6F3]/95 px-2.5 py-1 text-[10px] font-medium uppercase tracking-[0.14em] text-[#252522]">
                            By Enquiry
                          </span>
                        ) : null}
                      </div>

                      <div className="flex flex-1 flex-col justify-between p-4 space-y-4">
                        <div className="flex items-start justify-between gap-3">
                          <div className="min-w-0">
                            <Link
                              href={`/products/${item.slug}`}
                              className="block truncate text-sm font-medium text-[#111111] hover:text-[#792F36]"
                            >
                              {item.name}
                            </Link>
                            <p className="mt-0.5 truncate text-xs text-[#888780]">
                              {item.subtitle}
                            </p>
                          </div>
                          <p className="shrink-0 text-sm font-medium text-[#252522]">
                            {formatINR(item.price_paise)}
                          </p>
                        </div>

                        <div className="space-y-2 border-t border-[#EAE8E2] pt-3">
                          {otherCollections.length > 0 ? (
                            <select
                              aria-label={`Add ${item.name} to another collection`}
                              defaultValue=""
                              onChange={(e) => {
                                const targetId = e.target.value;
                                e.target.value = "";
                                void handleCopyToCollection(targetId, item.product_id);
                              }}
                              className="w-full border border-[#252522]/25 bg-transparent px-2.5 py-1.5 text-[11px] text-[#252522] focus:border-[#111111] focus:outline-none"
                            >
                              <option value="" disabled>
                                Save to another collection...
                              </option>
                              {otherCollections.map((c) => (
                                <option key={c.id} value={c.id}>
                                  {c.name}
                                </option>
                              ))}
                            </select>
                          ) : null}

                          <QuickAddToBagControl
                            productSlug={item.slug}
                            isPurchasable={!item.is_coming_soon && item.in_stock}
                            isComingSoon={Boolean(item.is_coming_soon)}
                          />

                          <div className="flex items-center gap-2">
                            <Link
                              href={`/products/${item.slug}`}
                              className="flex-1 border border-[#111111] py-2 text-center text-[11px] font-medium uppercase tracking-[0.14em] text-[#111111] transition-colors hover:bg-[#111111] hover:text-[#F7F6F3]"
                            >
                              View Piece
                            </Link>
                            <button
                              type="button"
                              disabled={busyId === `${activeCollection.id}:${item.product_id}`}
                              onClick={() =>
                                handleRemoveItem(activeCollection.id, item.product_id)
                              }
                              aria-label={`Remove ${item.name} from ${activeCollection.name}`}
                              data-testid={`wishlist-remove-${item.slug}`}
                              className="border border-[#252522]/25 px-3 py-2 text-[11px] uppercase tracking-[0.12em] text-[#888780] hover:border-[#792F36] hover:text-[#792F36]"
                            >
                              Remove
                            </button>
                          </div>
                        </div>
                      </div>
                    </article>
                  );
                })}
              </div>
            )}
          </section>
        </div>
      )}

      {activeCollection && activeCollection.items.length > 0 ? (
        <CompleteTheLook
          anchorProductId={activeCollection.items[0].product_id}
          anchorProductName={activeCollection.items[0].name}
          anchorCategorySlug={activeCollection.items[0].category_slug}
          heading="Complementary Pieces for Your Saved Items"
        />
      ) : null}
    </div>
  );
}
