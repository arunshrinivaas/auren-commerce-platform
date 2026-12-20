"use client";

import Link from "next/link";
import React, { useEffect, useMemo, useState } from "react";

import { commerceApi } from "@/lib/api-client";
import type {
  CareAskResult,
  CareHistoryItem,
  CareOrderItem,
  CareOrderSummary,
  CareReminder,
  Customer,
  ProductCareDetails,
} from "@/types/commerce";

export function PostPurchaseCareWorkspace() {
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [authChecked, setAuthChecked] = useState(false);

  const [orders, setOrders] = useState<CareOrderSummary[]>([]);
  const [selectedItem, setSelectedItem] = useState<CareOrderItem | null>(null);
  const [careDetails, setCareDetails] = useState<ProductCareDetails | null>(null);

  const [question, setQuestion] = useState("");
  const [askResult, setAskResult] = useState<CareAskResult | null>(null);
  const [asking, setAsking] = useState(false);

  const [reminders, setReminders] = useState<CareReminder[]>([]);
  const [history, setHistory] = useState<CareHistoryItem[]>([]);

  const [reminderConsent, setReminderConsent] = useState(false);
  const [reminderTitle, setReminderTitle] = useState("");
  const [reminderNote, setReminderNote] = useState("");
  const [reminderDate, setReminderDate] = useState(() => {
    const d = new Date(Date.now() + 7 * 24 * 60 * 60 * 1000);
    return d.toISOString().slice(0, 16);
  });
  const [reminderTz, setReminderTz] = useState("Asia/Kolkata");
  const [savingReminder, setSavingReminder] = useState(false);

  const [editingId, setEditingId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState("");

  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  const purchasedItems = useMemo(
    () => orders.flatMap((o) => o.items),
    [orders]
  );

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const me = await commerceApi.getMe();
        if (cancelled) return;
        setCustomer(me);
        setAuthChecked(true);
      } catch {
        if (cancelled) return;
        setCustomer(null);
        setAuthChecked(true);
        return;
      }

      try {
        const [ordersRes, remindersRes, historyRes] = await Promise.all([
          commerceApi.getCareOrders(),
          commerceApi.getCareReminders(),
          commerceApi.getCareHistory(),
        ]);
        if (cancelled) return;
        setOrders(ordersRes);
        setReminders(remindersRes);
        setHistory(historyRes);

        const firstItem = ordersRes.flatMap((o) => o.items)[0] ?? null;
        if (firstItem && firstItem.product_id) {
          setSelectedItem(firstItem);
          const care = await commerceApi.getProductCare(
            firstItem.product_id,
            firstItem.order_item_id
          );
          if (!cancelled) {
            setCareDetails(care);
          }
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load Post-Purchase Care."
          );
        }
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  const handleSelectItem = async (item: CareOrderItem) => {
    if (!item.product_id) return;
    setSelectedItem(item);
    setAskResult(null);
    setError(null);
    try {
      const care = await commerceApi.getProductCare(
        item.product_id,
        item.order_item_id
      );
      setCareDetails(care);
      const hist = await commerceApi.getCareHistory();
      setHistory(hist);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not load garment care."
      );
    }
  };

  const handleAsk = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedItem?.product_id || !question.trim()) return;
    setAsking(true);
    setError(null);
    try {
      const res = await commerceApi.askCareQuestion({
        product_id: selectedItem.product_id,
        order_item_id: selectedItem.order_item_id,
        question: question.trim(),
      });
      setAskResult(res);
      setCareDetails(res.care_details);
      const hist = await commerceApi.getCareHistory();
      setHistory(hist);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to answer care question."
      );
    } finally {
      setAsking(false);
    }
  };

  const handleCreateReminder = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedItem?.product_id || !reminderTitle.trim()) return;
    setSavingReminder(true);
    setError(null);
    setStatusMessage(null);
    try {
      if (reminderConsent) {
        await commerceApi.grantCareRemindersConsent(true);
      }
      const created = await commerceApi.createCareReminder({
        product_id: selectedItem.product_id,
        order_item_id: selectedItem.order_item_id,
        title: reminderTitle.trim(),
        note: reminderNote.trim() || undefined,
        scheduled_for: new Date(reminderDate).toISOString(),
        timezone: reminderTz,
        idempotency_key: `care-${selectedItem.product_id}-${reminderTitle.trim()}-${reminderDate}`,
      });
      setReminders((prev) => [...prev, created]);
      setReminderTitle("");
      setReminderNote("");
      setStatusMessage(`Care reminder scheduled for ${created.product_name}.`);
      const hist = await commerceApi.getCareHistory();
      setHistory(hist);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not create care reminder."
      );
    } finally {
      setSavingReminder(false);
    }
  };

  const handleToggleReminder = async (rem: CareReminder) => {
    setError(null);
    try {
      const updated = await commerceApi.updateCareReminder(rem.id, {
        is_enabled: !rem.is_enabled,
      });
      setReminders((prev) =>
        prev.map((r) => (r.id === rem.id ? updated : r))
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not update reminder."
      );
    }
  };

  const handleSaveEdit = async (remId: string) => {
    if (!editTitle.trim()) return;
    setError(null);
    try {
      const updated = await commerceApi.updateCareReminder(remId, {
        title: editTitle.trim(),
      });
      setReminders((prev) => prev.map((r) => (r.id === remId ? updated : r)));
      setEditingId(null);
      setEditTitle("");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not rename reminder."
      );
    }
  };

  const handleDeleteReminder = async (remId: string) => {
    setError(null);
    try {
      await commerceApi.deleteCareReminder(remId);
      setReminders((prev) => prev.filter((r) => r.id !== remId));
      setStatusMessage("Care reminder deleted.");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not delete reminder."
      );
    }
  };

  if (!authChecked) {
    return (
      <div className="mx-auto max-w-[1440px] px-4 py-16 sm:px-6 lg:px-10">
        <p className="text-xs uppercase tracking-[0.2em] text-[#5A5852]">
          Loading Post-Purchase Care…
        </p>
      </div>
    );
  }

  if (!customer) {
    return (
      <div className="mx-auto max-w-[1440px] px-4 py-16 sm:px-6 lg:px-10">
        <div className="max-w-xl border border-[#DDD6C8] bg-[#F8F6F1] p-8">
          <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#792F36]">
            AUREN Garment Care
          </p>
          <h1 className="mt-2 font-serif text-3xl text-[#111111]">
            Post-Purchase Care &amp; Longevity
          </h1>
          <p className="mt-3 text-sm leading-relaxed text-[#5A5852]">
            Sign in to view verified care instructions for your purchased AUREN
            pieces, ask product-specific care questions, and manage optional
            care reminders.
          </p>
          <Link
            href="/account/login?redirect=/intelligence/care"
            className="mt-6 inline-block bg-[#111111] px-6 py-3 text-xs font-medium uppercase tracking-[0.18em] text-[#F8F6F1] hover:bg-[#792F36]"
          >
            Sign In to Continue
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-[1440px] px-4 py-10 sm:px-6 lg:px-10">
      <div className="border-b border-[#DDD6C8] pb-6">
        <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#792F36]">
          AUREN Intelligence · Milestone 13.5
        </p>
        <h1 className="mt-2 font-serif text-3xl text-[#111111] sm:text-4xl">
          Post-Purchase Care Specialist
        </h1>
        <p className="mt-2 max-w-2xl text-sm leading-relaxed text-[#5A5852]">
          Verified fabric maintenance, washing, drying, and longevity guidance
          grounded strictly in AUREN&apos;s verified product-care records.
        </p>
      </div>

      {error && (
        <div
          role="alert"
          className="mt-6 border border-[#792F36]/40 bg-[#792F36]/5 px-4 py-3 text-sm text-[#792F36]"
        >
          {error}
        </div>
      )}

      {statusMessage && (
        <div className="mt-6 border border-[#252522]/30 bg-[#EBE6DC] px-4 py-3 text-sm text-[#111111]">
          {statusMessage}
        </div>
      )}

      <div className="mt-8 grid gap-8 lg:grid-cols-12">
        {/* Left: My Purchases */}
        <div className="space-y-6 lg:col-span-5">
          <section className="border border-[#DDD6C8] bg-[#F8F6F1] p-6">
            <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#5A5852]">
              My Purchases
            </p>
            {purchasedItems.length === 0 ? (
              <div className="mt-4 space-y-3">
                <p className="text-sm text-[#5A5852]">
                  You have no recorded AUREN orders yet. Once you place an
                  order, your garments and verified care specifications appear
                  here.
                </p>
                <Link
                  href="/shop"
                  className="inline-block border border-[#111111] px-4 py-2 text-[11px] font-medium uppercase tracking-[0.16em] text-[#111111] hover:bg-[#111111] hover:text-[#F8F6F1]"
                >
                  Explore Catalogue
                </Link>
              </div>
            ) : (
              <ul className="mt-4 space-y-3" data-testid="care-purchases-list">
                {purchasedItems.map((item) => {
                  const isSelected =
                    selectedItem?.order_item_id === item.order_item_id;
                  return (
                    <li key={item.order_item_id}>
                      <button
                        type="button"
                        onClick={() => handleSelectItem(item)}
                        data-testid={`care-select-item-${item.order_item_id}`}
                        className={`flex w-full items-center gap-4 border p-3 text-left transition-colors ${
                          isSelected
                            ? "border-[#111111] bg-white"
                            : "border-[#DDD6C8] bg-white/60 hover:border-[#111111]"
                        }`}
                      >
                        {item.primary_image_path ? (
                          // eslint-disable-next-line @next/next/no-img-element
                          <img
                            src={item.primary_image_path}
                            alt={item.product_name}
                            className="h-16 w-12 shrink-0 object-cover bg-[#EBE6DC]"
                          />
                        ) : (
                          <div className="h-16 w-12 shrink-0 bg-[#EBE6DC]" />
                        )}
                        <div className="min-w-0 flex-1">
                          <p className="truncate font-serif text-base text-[#111111]">
                            {item.product_name}
                          </p>
                          <p className="truncate text-xs text-[#5A5852]">
                            {item.variant_label} · Order {item.order_number}
                          </p>
                          <p className="mt-0.5 text-[10px] uppercase tracking-[0.12em] text-[#792F36]">
                            {item.order_status}
                          </p>
                        </div>
                      </button>
                      {item.order_status === "DELIVERED" && item.product_slug ? (
                        <div className="border-t border-[#EAE8E2] bg-white px-3 py-2 text-right">
                          <Link
                            href={`/products/${item.product_slug}#reviews`}
                            data-testid={`leave-review-cta-${item.product_slug}`}
                            className="text-[11px] font-medium uppercase tracking-[0.14em] text-[#111111] underline underline-offset-4 hover:text-[#792F36]"
                          >
                            Leave a Review
                          </Link>
                        </div>
                      ) : null}
                    </li>
                  );
                })}
              </ul>
            )}
          </section>

          {/* Care History */}
          <section className="border border-[#DDD6C8] bg-[#F8F6F1] p-6">
            <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#5A5852]">
              Care History
            </p>
            {history.length === 0 ? (
              <p className="mt-3 text-sm text-[#5A5852]">
                No care interactions recorded yet.
              </p>
            ) : (
              <ul className="mt-4 space-y-2.5" data-testid="care-history-list">
                {history.slice(0, 8).map((h) => (
                  <li
                    key={h.id}
                    className="border border-[#DDD6C8] bg-white p-3 text-xs"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-[#111111]">
                        {h.product_name}
                      </span>
                      <span className="text-[10px] uppercase tracking-[0.12em] text-[#5A5852]">
                        {h.interaction_type}
                      </span>
                    </div>
                    {h.question && (
                      <p className="mt-1 italic text-[#5A5852]">
                        &ldquo;{h.question}&rdquo;
                      </p>
                    )}
                    {h.answer_summary && (
                      <p className="mt-1 text-[#252522] line-clamp-2">
                        {h.answer_summary}
                      </p>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>

        {/* Right: Care Instructions + Care Assistant + Care Reminders */}
        <div className="space-y-6 lg:col-span-7">
          {/* Care Instructions */}
          <section
            className="border border-[#DDD6C8] bg-[#F8F6F1] p-6"
            data-testid="care-instructions-panel"
          >
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#5A5852]">
                  Verified Care Instructions
                </p>
                <h2 className="mt-1 font-serif text-2xl text-[#111111]">
                  {careDetails?.product_name ?? "Select a Purchased Piece"}
                </h2>
              </div>
              {careDetails && (
                <span
                  data-testid="care-verification-badge"
                  className="border border-[#DDD6C8] bg-white px-2.5 py-1 text-[10px] font-medium uppercase tracking-[0.14em] text-[#111111]"
                >
                  {careDetails.verification_status}
                </span>
              )}
            </div>

            {!careDetails ? (
              <p className="mt-4 text-sm text-[#5A5852]">
                Select a purchased garment from My Purchases to inspect its
                verified care instructions.
              </p>
            ) : !careDetails.has_verified_care ? (
              <div className="mt-4 border-l-2 border-[#792F36] bg-white p-4 text-sm text-[#252522]">
                <p className="font-medium text-[#792F36]">
                  Verified Care Instructions Unavailable
                </p>
                <p className="mt-1">{careDetails.fallback_guidance}</p>
              </div>
            ) : (
              <div className="mt-4 space-y-4">
                <p className="text-xs text-[#5A5852]">
                  Source: {careDetails.source_reference}
                </p>
                <div className="grid gap-3 text-xs sm:grid-cols-2">
                  {careDetails.fabric_composition && (
                    <div className="border border-[#DDD6C8] bg-white p-3">
                      <span className="block text-[#5A5852]">Material</span>
                      <span className="mt-0.5 block font-medium text-[#111111]">
                        {careDetails.fabric_composition}
                      </span>
                    </div>
                  )}
                  {careDetails.washing_method && (
                    <div className="border border-[#DDD6C8] bg-white p-3">
                      <span className="block text-[#5A5852]">Washing</span>
                      <span className="mt-0.5 block font-medium text-[#111111]">
                        {careDetails.washing_method}
                        {careDetails.max_washing_temp
                          ? ` (${careDetails.max_washing_temp})`
                          : ""}
                      </span>
                    </div>
                  )}
                  {careDetails.drying_method && (
                    <div className="border border-[#DDD6C8] bg-white p-3">
                      <span className="block text-[#5A5852]">Drying</span>
                      <span className="mt-0.5 block font-medium text-[#111111]">
                        {careDetails.drying_method}
                      </span>
                    </div>
                  )}
                  {(careDetails.ironing_temperature ||
                    careDetails.dry_cleaning_instructions) && (
                    <div className="border border-[#DDD6C8] bg-white p-3">
                      <span className="block text-[#5A5852]">
                        Ironing / Dry Cleaning
                      </span>
                      <span className="mt-0.5 block font-medium text-[#111111]">
                        {careDetails.ironing_temperature ??
                          careDetails.dry_cleaning_instructions}
                      </span>
                    </div>
                  )}
                </div>

                {careDetails.special_care_warnings.length > 0 && (
                  <ul className="space-y-1 border-l-2 border-[#792F36] pl-3 text-xs text-[#792F36]">
                    {careDetails.special_care_warnings.map((w, i) => (
                      <li key={i}>{w}</li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </section>

          {/* Care Assistant */}
          <section className="border border-[#DDD6C8] bg-[#F8F6F1] p-6">
            <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#5A5852]">
              Care Assistant
            </p>
            <form onSubmit={handleAsk} className="mt-3 space-y-3">
              <div className="flex flex-col gap-2 sm:flex-row">
                <input
                  type="text"
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="Ask about washing, drying, ironing, or stain care…"
                  disabled={!selectedItem?.product_id}
                  data-testid="care-question-input"
                  className="flex-1 border border-[#DDD6C8] bg-white px-3 py-2.5 text-sm text-[#111111] focus:border-[#111111] focus:outline-none disabled:opacity-50"
                />
                <button
                  type="submit"
                  disabled={asking || !selectedItem?.product_id || !question.trim()}
                  data-testid="care-ask-button"
                  className="bg-[#111111] px-5 py-2.5 text-xs font-medium uppercase tracking-[0.16em] text-[#F8F6F1] hover:bg-[#792F36] disabled:opacity-50"
                >
                  {asking ? "Checking…" : "Ask Specialist"}
                </button>
              </div>
            </form>

            {askResult && (
              <div
                className="mt-4 border border-[#DDD6C8] bg-white p-4 text-sm text-[#252522]"
                data-testid="care-ask-answer"
              >
                <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[#792F36]">
                  {askResult.verification_status} · {askResult.source_reference}
                </p>
                <p className="mt-1.5 leading-relaxed">{askResult.answer}</p>
              </div>
            )}
          </section>

          {/* Care Reminders */}
          <section className="border border-[#DDD6C8] bg-[#F8F6F1] p-6">
            <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#5A5852]">
              Customer-Consented Care Reminders
            </p>
            <form onSubmit={handleCreateReminder} className="mt-4 space-y-3">
              <div className="grid gap-3 sm:grid-cols-2">
                <input
                  type="text"
                  value={reminderTitle}
                  onChange={(e) => setReminderTitle(e.target.value)}
                  placeholder="Reminder title (e.g. Inspect knitwear storage)"
                  disabled={!selectedItem?.product_id}
                  data-testid="care-reminder-title"
                  className="border border-[#DDD6C8] bg-white px-3 py-2 text-sm text-[#111111] focus:border-[#111111] focus:outline-none"
                />
                <input
                  type="datetime-local"
                  value={reminderDate}
                  onChange={(e) => setReminderDate(e.target.value)}
                  disabled={!selectedItem?.product_id}
                  data-testid="care-reminder-date"
                  className="border border-[#DDD6C8] bg-white px-3 py-2 text-sm text-[#111111] focus:border-[#111111] focus:outline-none"
                />
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <input
                  type="text"
                  value={reminderNote}
                  onChange={(e) => setReminderNote(e.target.value)}
                  placeholder="Optional note"
                  disabled={!selectedItem?.product_id}
                  className="border border-[#DDD6C8] bg-white px-3 py-2 text-sm text-[#111111] focus:border-[#111111] focus:outline-none"
                />
                <select
                  value={reminderTz}
                  onChange={(e) => setReminderTz(e.target.value)}
                  className="border border-[#DDD6C8] bg-white px-3 py-2 text-sm text-[#111111] focus:border-[#111111] focus:outline-none"
                >
                  <option value="Asia/Kolkata">Asia/Kolkata (IST)</option>
                  <option value="UTC">UTC</option>
                  <option value="Europe/London">Europe/London</option>
                  <option value="America/New_York">America/New_York</option>
                </select>
              </div>

              <label className="flex items-start gap-2.5 text-xs text-[#252522]">
                <input
                  type="checkbox"
                  checked={reminderConsent}
                  onChange={(e) => setReminderConsent(e.target.checked)}
                  data-testid="care-reminder-consent"
                  className="mt-0.5"
                />
                <span>
                  I consent to AUREN storing and scheduling this optional care
                  reminder (CARE_REMINDERS). No unsolicited recurring alerts
                  will be sent.
                </span>
              </label>

              <button
                type="submit"
                disabled={
                  savingReminder ||
                  !selectedItem?.product_id ||
                  !reminderTitle.trim()
                }
                data-testid="care-reminder-submit"
                className="bg-[#792F36] px-5 py-2.5 text-xs font-medium uppercase tracking-[0.16em] text-[#F8F6F1] hover:bg-[#111111] disabled:opacity-50"
              >
                {savingReminder ? "Scheduling…" : "Schedule Care Reminder"}
              </button>
            </form>

            {reminders.length > 0 && (
              <ul
                className="mt-5 space-y-2.5"
                data-testid="care-reminders-list"
              >
                {reminders.map((rem) => (
                  <li
                    key={rem.id}
                    className="flex flex-wrap items-center justify-between gap-3 border border-[#DDD6C8] bg-white p-3 text-xs"
                  >
                    <div className="min-w-0 flex-1">
                      {editingId === rem.id ? (
                        <div className="flex gap-2">
                          <input
                            type="text"
                            value={editTitle}
                            onChange={(e) => setEditTitle(e.target.value)}
                            className="border border-[#111111] px-2 py-1 text-xs"
                          />
                          <button
                            type="button"
                            onClick={() => handleSaveEdit(rem.id)}
                            className="bg-[#111111] px-2.5 py-1 text-[10px] uppercase text-white"
                          >
                            Save
                          </button>
                        </div>
                      ) : (
                        <>
                          <p className="font-semibold text-[#111111]">
                            {rem.title}
                          </p>
                          <p className="text-[#5A5852]">
                            {rem.product_name} ·{" "}
                            {new Date(rem.scheduled_at_utc).toLocaleString()} (
                            {rem.timezone}) · {rem.delivery_status}
                          </p>
                        </>
                      )}
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => {
                          setEditingId(rem.id);
                          setEditTitle(rem.title);
                        }}
                        className="border border-[#DDD6C8] px-2.5 py-1 text-[10px] uppercase tracking-[0.12em] text-[#111111]"
                      >
                        Edit
                      </button>
                      <button
                        type="button"
                        onClick={() => handleToggleReminder(rem)}
                        className="border border-[#DDD6C8] px-2.5 py-1 text-[10px] uppercase tracking-[0.12em] text-[#111111]"
                      >
                        {rem.is_enabled ? "Disable" : "Enable"}
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeleteReminder(rem.id)}
                        data-testid={`care-reminder-delete-${rem.id}`}
                        className="border border-[#DDD6C8] px-2.5 py-1 text-[10px] uppercase tracking-[0.12em] text-[#792F36]"
                      >
                        Delete
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
