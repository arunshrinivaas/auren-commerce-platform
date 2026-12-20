"use client";

import Link from "next/link";
import React, { useEffect, useState } from "react";

import { ProfileIntelligenceDashboard } from "@/components/account/ProfileIntelligenceDashboard";
import { UnifiedCustomerIntelligencePanel } from "@/components/intelligence/UnifiedCustomerIntelligencePanel";
import { WorkflowHistoryPanel } from "@/components/account/WorkflowHistoryPanel";
import { EditorialSkeleton } from "@/components/shared/EditorialSkeleton";

import { useCart } from "@/hooks/useCart";
import { commerceApi } from "@/lib/api-client";
import { formatINR, formatShortDate } from "@/lib/format";
import type { Customer, Order } from "@/types/commerce";

export default function AccountPage() {
  const { refreshCart } = useCart();

  const [customer, setCustomer] = useState<Customer | null>(null);
  const [orders, setOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [mode, setMode] = useState<"login" | "register">("login");
  const [error, setError] = useState<string | null>(null);
  const [authNotice, setAuthNotice] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  // Auth form fields
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");

  // Profile update fields
  const [editFirstName, setEditFirstName] = useState("");
  const [editLastName, setEditLastName] = useState("");
  const [editPhone, setEditPhone] = useState("");

  useEffect(() => {
    let active = true;
    commerceApi
      .getMe()
      .then(async (me) => {
        if (!active) return;
        setCustomer(me);
        setEditFirstName(me.first_name);
        setEditLastName(me.last_name);
        setEditPhone(me.phone || "");
        const myOrders = await commerceApi.getMyOrders();
        if (active) setOrders(myOrders);
      })
      .catch(() => {
        if (active) {
          setCustomer(null);
          setOrders([]);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function handleAuthSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (submitting) return;
    setError(null);
    setAuthNotice(null);
    setSubmitting(true);
    const wasRegister = mode === "register";
    try {
      if (mode === "login") {
        await commerceApi.login({ email, password });
      } else {
        await commerceApi.register({
          email,
          password,
          first_name: firstName,
          last_name: lastName,
        });
        setAuthNotice(
          `Account created for ${email.trim().toLowerCase()}. Signing you in…`
        );
      }
      await refreshCart();
      window.dispatchEvent(new Event("auren:auth-changed"));
      const me = await commerceApi.getMe();
      setCustomer(me);
      setEditFirstName(me.first_name);
      setEditLastName(me.last_name);
      setEditPhone(me.phone || "");
      const myOrders = await commerceApi.getMyOrders();
      setOrders(myOrders);
      if (wasRegister) {
        setStatusMsg("Your AUREN client account has been created and signed in.");
      }
    } catch (err) {
      if (wasRegister) {
        // If registration succeeded on the backend but session cookie was not persisted,
        // switch cleanly to Sign In while preserving the customer's email.
        const msg = err instanceof Error ? err.message : "Authentication failed.";
        if (msg.toLowerCase().includes("authentication required")) {
          setMode("login");
          setPassword("");
          setAuthNotice(
            `Account created for ${email.trim().toLowerCase()}. Please sign in with your password to continue.`
          );
          return;
        }
      }
      setError(
        err instanceof Error ? err.message : "Authentication failed."
      );
    } finally {
      setSubmitting(false);
    }
  }

  async function handleProfileSave(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setStatusMsg(null);
    try {
      const updated = await commerceApi.updateMe({
        first_name: editFirstName,
        last_name: editLastName,
        phone: editPhone || undefined,
      });
      setCustomer(updated);
      setStatusMsg("Profile updated.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to update profile.");
    }
  }

  async function handleLogout() {
    await commerceApi.logout();
    setCustomer(null);
    setOrders([]);
    await refreshCart();
    window.dispatchEvent(new Event("auren:auth-changed"));
  }

  return (
    <div className="auren-container-editorial auren-page-py">
      <div className="flex items-end justify-between border-b border-[#EAE8E2] pb-6">
        <div>
          <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
            Client Portal
          </p>
          <h1 className="mt-2 auren-h1 font-medium text-[#111111]">Account</h1>
        </div>
        {customer ? (
          <button
            type="button"
            onClick={handleLogout}
            className="border border-[#252522]/30 px-4 py-2 text-xs uppercase tracking-[0.14em] text-[#252522] hover:border-[#111111]"
          >
            Sign Out
          </button>
        ) : null}
      </div>

      {loading ? (
        <EditorialSkeleton variant="list" label="Checking session" />
      ) : !customer ? (
        <div className="mx-auto mt-12 max-w-md border border-[#EAE8E2] p-6 sm:p-8">
          <div className="flex border-b border-[#EAE8E2]">
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError(null);
                setAuthNotice(null);
              }}
              className={`flex-1 pb-3 text-xs font-medium uppercase tracking-[0.14em] ${
                mode === "login"
                  ? "border-b-2 border-[#111111] text-[#111111]"
                  : "text-[#888780]"
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setError(null);
                setAuthNotice(null);
              }}
              className={`flex-1 pb-3 text-xs font-medium uppercase tracking-[0.14em] ${
                mode === "register"
                  ? "border-b-2 border-[#111111] text-[#111111]"
                  : "text-[#888780]"
              }`}
            >
              Create Account
            </button>
          </div>

          {authNotice ? (
            <p
              role="status"
              data-testid="auth-notice"
              className="mt-4 border border-[#252522]/15 bg-[#FAF8F4] px-3 py-2 text-xs text-[#252522]"
            >
              {authNotice}
            </p>
          ) : null}

          {error ? (
            <p role="alert" data-testid="auth-error" className="mt-4 text-xs text-[#792F36]">
              {error}
            </p>
          ) : null}

          <form onSubmit={handleAuthSubmit} className="mt-6 space-y-4">
            {mode === "register" ? (
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label htmlFor="auth-first-name" className="block text-xs text-[#888780]">
                    First Name
                  </label>
                  <input
                    id="auth-first-name"
                    type="text"
                    required
                    value={firstName}
                    onChange={(e) => setFirstName(e.target.value)}
                    className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2.5 text-sm focus:border-[#111111] focus:outline-none"
                  />
                </div>
                <div>
                  <label htmlFor="auth-last-name" className="block text-xs text-[#888780]">
                    Last Name
                  </label>
                  <input
                    id="auth-last-name"
                    type="text"
                    required
                    value={lastName}
                    onChange={(e) => setLastName(e.target.value)}
                    className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2.5 text-sm focus:border-[#111111] focus:outline-none"
                  />
                </div>
              </div>
            ) : null}

            <div>
              <label htmlFor="auth-email" className="block text-xs text-[#888780]">Email</label>
              <input
                id="auth-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2.5 text-sm focus:border-[#111111] focus:outline-none"
              />
            </div>

            <div>
              <label htmlFor="auth-password" className="block text-xs text-[#888780]">Password</label>
              <input
                id="auth-password"
                type="password"
                required
                minLength={mode === "register" ? 8 : 1}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2.5 text-sm focus:border-[#111111] focus:outline-none"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              data-testid="auth-submit-button"
              className="w-full border border-[#111111] bg-[#111111] py-3.5 text-xs font-medium uppercase tracking-[0.16em] text-[#F7F6F3] hover:bg-[#252522] disabled:cursor-not-allowed disabled:opacity-60"
            >
              {submitting
                ? mode === "login"
                  ? "Signing In…"
                  : "Creating Account…"
                : mode === "login"
                  ? "Sign In"
                  : "Create Account"}
            </button>
          </form>
        </div>
      ) : (
        <>
          {statusMsg ? (
            <div
              role="status"
              data-testid="account-auth-confirmation"
              className="mt-6 border border-[#252522]/20 bg-[#FAF8F4] px-4 py-3 text-xs text-[#111111]"
            >
              {statusMsg}
            </div>
          ) : null}

          <div className="mt-8 flex flex-wrap items-center justify-between gap-4 border border-[#252522]/15 bg-[#FAF8F4] px-5 py-4">
            <div>
              <p className="text-[11px] uppercase tracking-[0.16em] text-[#5C5952]">
                AUREN Intelligence · Studio &amp; Wardrobe
              </p>
              <p className="text-sm text-[#111111]">
                Preview garments on your 3D body model, manage your Digital Wardrobe, and tailor your intelligence profile.
              </p>
            </div>
            <div className="flex flex-wrap gap-2.5">
              <Link
                href="/intelligence/tryon"
                data-testid="account-tryon-link"
                className="border border-[#111111] bg-[#111111] px-4 py-2 text-[11px] uppercase tracking-[0.14em] text-white hover:bg-[#252522]"
              >
                Open 3D Virtual Try-On
              </Link>
              <Link
                href="/intelligence/wardrobe"
                data-testid="account-wardrobe-link"
                className="border border-[#111111] bg-white px-4 py-2 text-[11px] uppercase tracking-[0.14em] text-[#111111] hover:bg-[#111111] hover:text-white"
              >
                Digital Wardrobe
              </Link>
            </div>
          </div>

          <ProfileIntelligenceDashboard />
          <UnifiedCustomerIntelligencePanel />

          <div className="mt-10 grid grid-cols-1 gap-12 lg:grid-cols-12">
          <section className="lg:col-span-5">
            <h2 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
              Profile Details
            </h2>
            <p className="mt-1 text-xs text-[#888780]">{customer.email}</p>

            {statusMsg ? (
              <p className="mt-3 text-xs text-[#252522]">{statusMsg}</p>
            ) : null}
            {error ? (
              <p className="mt-3 text-xs text-[#792F36]">{error}</p>
            ) : null}

            <form onSubmit={handleProfileSave} className="mt-5 space-y-4">
              <div>
                <label htmlFor="profile-first-name" className="block text-xs text-[#888780]">
                  First Name
                </label>
                <input
                  id="profile-first-name"
                  type="text"
                  required
                  value={editFirstName}
                  onChange={(e) => setEditFirstName(e.target.value)}
                  className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-sm focus:border-[#111111] focus:outline-none"
                />
              </div>
              <div>
                <label htmlFor="profile-last-name" className="block text-xs text-[#888780]">Last Name</label>
                <input
                  id="profile-last-name"
                  type="text"
                  required
                  value={editLastName}
                  onChange={(e) => setEditLastName(e.target.value)}
                  className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-sm focus:border-[#111111] focus:outline-none"
                />
              </div>
              <div>
                <label htmlFor="profile-phone" className="block text-xs text-[#888780]">Phone</label>
                <input
                  id="profile-phone"
                  type="tel"
                  value={editPhone}
                  onChange={(e) => setEditPhone(e.target.value)}
                  className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-sm focus:border-[#111111] focus:outline-none"
                />
              </div>
              <button
                type="submit"
                className="border border-[#111111] bg-[#111111] px-5 py-2.5 text-xs font-medium uppercase tracking-[0.14em] text-[#F7F6F3]"
              >
                Save Changes
              </button>
            </form>

            <div className="mt-8 border-t border-[#EAE8E2] pt-6">
              <h3 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
                Measurements &amp; Privacy Consent
              </h3>
              <p className="mt-1.5 text-xs leading-relaxed text-[#888780]">
                Manage your encrypted measurement profiles, storage and bespoke production
                consents, and audit history.
              </p>
              <Link
                href="/account/measurements"
                className="mt-4 inline-block border border-[#252522] px-4 py-2 text-[11px] font-medium uppercase tracking-[0.16em] text-[#111111] hover:bg-[#EAE8E2]"
              >
                Manage Measurements &amp; Consent
              </Link>
            </div>

            <div className="mt-6 border-t border-[#EAE8E2] pt-6">
              <h3 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
                Atelier Bespoke Commissions
              </h3>
              <p className="mt-1.5 text-xs leading-relaxed text-[#888780]">
                Track consultations, pattern revisions, approvals, and handcrafted
                manufacturing status.
              </p>
              <Link
                href="/account/commissions"
                className="mt-4 inline-block border border-[#252522] px-4 py-2 text-[11px] font-medium uppercase tracking-[0.16em] text-[#111111] hover:bg-[#EAE8E2]"
              >
                View Bespoke Commissions
              </Link>
            </div>

            <div className="mt-6 border-t border-[#EAE8E2] pt-6">
              <h3 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
                My Wardrobe &amp; Garment Care
              </h3>
              <p className="mt-1.5 text-xs leading-relaxed text-[#888780]">
                Organise owned garments, style outfits, inspect verified care
                instructions, and manage care reminders.
              </p>
              <div className="mt-4 flex flex-wrap gap-3">
                <Link
                  href="/account/wardrobe"
                  data-testid="account-my-wardrobe-link"
                  className="inline-block border border-[#252522] px-4 py-2 text-[11px] font-medium uppercase tracking-[0.16em] text-[#111111] hover:bg-[#EAE8E2]"
                >
                  My Wardrobe
                </Link>
                <Link
                  href="/account/orders"
                  data-testid="account-orders-care-link"
                  className="inline-block border border-[#252522] px-4 py-2 text-[11px] font-medium uppercase tracking-[0.16em] text-[#111111] hover:bg-[#EAE8E2]"
                >
                  Orders &amp; Garment Care
                </Link>
                <Link
                  href="/account/preferences"
                  data-testid="account-preferences-link"
                  className="inline-block border border-[#252522] px-4 py-2 text-[11px] font-medium uppercase tracking-[0.16em] text-[#111111] hover:bg-[#EAE8E2]"
                >
                  Style Preferences
                </Link>
              </div>
            </div>

            <WorkflowHistoryPanel />
          </section>

          <section className="lg:col-span-7">
            <h2 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
              Order History ({orders.length})
            </h2>
            {orders.length === 0 ? (
              <p className="mt-4 text-xs text-[#888780]">
                You have not placed any orders yet.
              </p>
            ) : (
              <ul className="mt-4 divide-y divide-[#EAE8E2] border-y border-[#EAE8E2]">
                {orders.map((order) => {
                  const mfgItems = order.items.filter((i) => i.production_code);
                  const stages = [
                    "ORDER_ACCEPTED",
                    "MATERIAL_ALLOCATION",
                    "IN_PRODUCTION",
                    "QUALITY_INSPECTION",
                    "READY_FOR_DISPATCH",
                    "COMPLETED",
                  ];
                  return (
                    <li key={order.id} className="space-y-3 py-4 text-xs">
                      <div className="flex items-center justify-between">
                        <div>
                          <Link
                            href={`/orders/${order.order_number}`}
                            className="font-medium text-[#111111] underline"
                          >
                            {order.order_number}
                          </Link>
                          <p className="mt-0.5 text-[#888780]">
                            {formatShortDate(order.created_at)} · {order.status} ·{" "}
                            {order.items.length}{" "}
                            {order.items.length === 1 ? "item" : "items"}
                          </p>
                        </div>
                        <p className="font-medium text-[#111111]">
                          {formatINR(order.total_paise)}
                        </p>
                      </div>

                      {mfgItems.map((mi) => {
                        const currentIdx = stages.indexOf(
                          mi.manufacturing_status || "ORDER_ACCEPTED"
                        );
                        return (
                          <div
                            key={mi.id}
                            className="border border-[#EAE8E2] bg-[#EAE8E2]/25 p-3 space-y-2"
                          >
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <span className="font-medium text-[#111111]">
                                {mi.product_name} ({mi.production_code})
                              </span>
                              <span className="border border-[#252522]/25 px-1.5 py-0.5 text-[10px] uppercase tracking-[0.14em] text-[#252522]">
                                {(mi.manufacturing_status || "ORDER_ACCEPTED").replace(
                                  /_/g,
                                  " "
                                )}
                              </span>
                            </div>
                            {currentIdx >= 0 && (
                              <div className="grid grid-cols-6 gap-1 pt-1">
                                {stages.map((st, idx) => (
                                  <div
                                    key={st}
                                    title={st.replace(/_/g, " ")}
                                    className={`h-1.5 ${
                                      idx <= currentIdx
                                        ? "bg-[#111111]"
                                        : "bg-[#252522]/15"
                                    }`}
                                  />
                                ))}
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </li>
                  );
                })}
              </ul>
            )}
          </section>
          </div>
        </>
      )}
    </div>
  );
}
