"use client";

import { MessageSquare, X } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import React, { useEffect, useMemo, useRef, useState } from "react";

import { commerceApi } from "@/lib/api-client";
import {
  appendSharedConversation,
  readSharedConversation,
} from "@/lib/conversation-history";
import { formatINR } from "@/lib/format";
import { getProductPrimaryImage } from "@/lib/media-assets";
import type {
  AssistantPageContext,
  AssistantPendingAction,
  AssistantProductCard,
  CommerceWorkflow,
} from "@/types/commerce";

interface AssistantMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  products?: AssistantProductCard[];
  visualizationUrl?: string | null;
  pendingAction?: AssistantPendingAction | null;
  workflow?: CommerceWorkflow | null;
  actionStatus?: string | null;
}

interface AssistantEventDetail {
  page_context?: AssistantPageContext;
  product_id?: string;
  product_slug?: string;
  order_item_id?: string;
  initial_prompt?: string;
}

function inferPageContext(pathname: string): AssistantPageContext {
  if (pathname.startsWith("/products/")) return "pdp";
  if (pathname.startsWith("/account/wardrobe") || pathname.startsWith("/intelligence/wardrobe")) return "wardrobe";
  if (pathname.startsWith("/account/orders") || pathname.startsWith("/orders/") || pathname.startsWith("/intelligence/care")) return "orders";
  if (pathname.startsWith("/wishlist")) return "wishlist";
  if (pathname.startsWith("/cart")) return "cart";
  if (pathname.startsWith("/account")) return "account";
  if (pathname.startsWith("/intelligence/visualizer")) return "visualizer";
  return "shop";
}

export function openAurenAssistant(detail?: AssistantEventDetail) {
  if (typeof window !== "undefined") {
    window.dispatchEvent(new CustomEvent("auren:open-assistant", { detail }));
  }
}

export function UnifiedAurenAssistant() {
  const pathname = usePathname() || "/";
  const [isOpen, setIsOpen] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<AssistantMessage[]>([]);

  useEffect(() => {
    const syncFromShared = () => {
      const shared = readSharedConversation();
      if (shared.length === 0) return;
      setMessages((prev) => {
        if (prev.length > 0) return prev;
        return shared.map((entry) => ({
          id: entry.id,
          role: entry.role,
          content: entry.content,
        }));
      });
    };
    syncFromShared();
    window.addEventListener("auren:conversation-updated", syncFromShared);
    return () =>
      window.removeEventListener("auren:conversation-updated", syncFromShared);
  }, []);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [overrideCtx, setOverrideCtx] = useState<AssistantEventDetail | null>(null);
  const msgCounterRef = useRef(0);

  const pageContext = useMemo(
    () => overrideCtx?.page_context ?? inferPageContext(pathname),
    [overrideCtx, pathname]
  );

  const productSlugFromPath = useMemo(() => {
    if (overrideCtx?.product_slug) return overrideCtx.product_slug;
    if (pathname.startsWith("/products/")) {
      return pathname.replace("/products/", "").split("/")[0] || undefined;
    }
    return undefined;
  }, [overrideCtx, pathname]);

  useEffect(() => {
    function handleOpen(e: Event) {
      const detail = (e as CustomEvent<AssistantEventDetail | undefined>).detail;
      if (detail) {
        setOverrideCtx(detail);
        if (detail.initial_prompt) {
          setInput(detail.initial_prompt);
        }
      }
      setIsOpen(true);
    }
    window.addEventListener("auren:open-assistant", handleOpen);
    return () => window.removeEventListener("auren:open-assistant", handleOpen);
  }, []);

  async function sendMessage(text: string) {
    const trimmed = text.trim();
    if (!trimmed || loading) return;

    msgCounterRef.current += 1;
    const userMsg: AssistantMessage = {
      id: `u-${msgCounterRef.current}`,
      role: "user",
      content: trimmed,
    };
    const nextHistory = [...messages, userMsg].slice(-8).map((m) => ({
      role: m.role,
      content: m.content,
    }));

    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);
    setError(null);

    try {
      const res = await commerceApi.assistantChat({
        message: trimmed,
        session_id: sessionId,
        context: {
          page_context: pageContext,
          product_id: overrideCtx?.product_id ?? null,
          product_slug: productSlugFromPath ?? null,
          order_item_id: overrideCtx?.order_item_id ?? null,
        },
        history: nextHistory,
      });
      setSessionId(res.session_id);
      const assistantMsg: AssistantMessage = {
        id: res.trace_id || `a-${msgCounterRef.current}`,
        role: "assistant",
        content: res.answer,
        products: res.products,
        visualizationUrl: res.visualization_image_url,
        pendingAction: res.pending_action,
        workflow: res.workflow,
      };
      setMessages((prev) => [...prev, assistantMsg]);
      appendSharedConversation([
        {
          id: userMsg.id,
          role: "user",
          content: userMsg.content,
          source: "assistant",
          createdAt: new Date().toISOString(),
        },
        {
          id: assistantMsg.id,
          role: "assistant",
          content: assistantMsg.content,
          source: "assistant",
          createdAt: new Date().toISOString(),
        },
      ]);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Assistant temporarily unavailable."
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleConfirm(
    msgId: string,
    action: AssistantPendingAction,
    decision: "APPROVED" | "REJECTED"
  ) {
    try {
      const res = await commerceApi.assistantConfirm({
        proposal_id: action.proposal_id,
        expected_payload_hash: action.payload_hash,
        decision,
      });
      setMessages((prev) =>
        prev.map((m) =>
          m.id === msgId ? { ...m, actionStatus: res.message } : m
        )
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to confirm action."
      );
    }
  }

  const quickPrompts =
    pageContext === "pdp"
      ? [
          "Which size should I buy?",
          "Complete this look under ₹5,000",
          "How should I maintain this piece?",
        ]
      : pageContext === "wardrobe"
        ? [
            "Build an outfit using clothes I already own",
            "Find me something suitable for a dinner",
          ]
        : [
            "Find me something suitable for a dinner",
            "Build an outfit using clothes I already own",
          ];

  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-y-0 right-0 z-50 flex w-full max-w-md flex-col border-l border-[#EAE8E2] bg-[#F7F6F3]"
          role="dialog"
          aria-modal="true"
          aria-label="AUREN Assistant"
          data-testid="auren-assistant-drawer"
        >
          <div className="flex items-center justify-between border-b border-[#EAE8E2] px-5 py-4">
            <div>
              <p className="text-[10px] uppercase tracking-[0.18em] text-[#888780]">
                Client Concierge · {pageContext.toUpperCase()}
              </p>
              <h2 className="font-serif text-lg text-[#111111]">
                AUREN Assistant
              </h2>
            </div>
            <button
              type="button"
              onClick={() => setIsOpen(false)}
              aria-label="Close AUREN Assistant"
              className="p-1.5 text-[#252522] hover:text-[#111111]"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          <div className="flex-1 space-y-4 overflow-y-auto p-5 text-xs">
            {messages.length === 0 && (
              <div className="space-y-3 border border-[#EAE8E2] bg-white p-4">
                <p className="text-[#252522] leading-relaxed">
                  Ask about sizing, wardrobe styling, look completion, or
                  verified garment care.
                </p>
                <div className="flex flex-wrap gap-2">
                  {quickPrompts.map((qp) => (
                    <button
                      key={qp}
                      type="button"
                      onClick={() => void sendMessage(qp)}
                      className="border border-[#EAE8E2] bg-[#F7F6F3] px-2.5 py-1.5 text-left text-[11px] text-[#111111] hover:border-[#111111]"
                    >
                      {qp}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((m) => (
              <div
                key={m.id}
                className={
                  m.role === "user"
                    ? "ml-8 border border-[#111111] bg-[#111111] p-3 text-[#F7F6F3]"
                    : "mr-4 space-y-3 border border-[#EAE8E2] bg-white p-3.5 text-[#252522]"
                }
              >
                <p className="leading-relaxed">{m.content}</p>

                {m.visualizationUrl && (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={m.visualizationUrl}
                    alt="Outfit visualisation"
                    className="w-full aspect-[4/5] object-cover bg-[#EAE8E2]"
                  />
                )}

                {m.products && m.products.length > 0 && (
                  <div className="grid grid-cols-2 gap-2.5 pt-1">
                    {m.products.map((p) => (
                      <Link
                        key={p.product_id}
                        href={`/products/${p.slug}`}
                        onClick={() => setIsOpen(false)}
                        className="block border border-[#EAE8E2] bg-[#F7F6F3] p-2 hover:border-[#111111]"
                      >
                        {/* eslint-disable-next-line @next/next/no-img-element */}
                        <img
                          src={
                            getProductPrimaryImage(
                              p.slug,
                              p.primary_image_path ?? null
                            ) ?? undefined
                          }
                          alt={p.name}
                          className="w-full aspect-[3/4] object-cover bg-[#EAE8E2]"
                        />
                        <p className="mt-1.5 truncate font-medium text-[#111111]">
                          {p.name}
                        </p>
                        <p className="text-[11px] text-[#888780]">
                          {formatINR(p.price_paise)}
                          {p.recommended_size
                            ? ` · Size ${p.recommended_size}`
                            : ""}
                        </p>
                      </Link>
                    ))}
                  </div>
                )}

                {m.pendingAction && !m.actionStatus && (
                  <div
                    className="border-t border-[#EAE8E2] pt-2.5 space-y-2"
                    data-testid="assistant-pending-action"
                  >
                    <p className="text-[11px] font-medium text-[#111111]">
                      {m.pendingAction.summary}
                    </p>
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={() =>
                          void handleConfirm(
                            m.id,
                            m.pendingAction as AssistantPendingAction,
                            "APPROVED"
                          )
                        }
                        data-testid="assistant-confirm-approve"
                        className="bg-[#792F36] px-3 py-1.5 text-[10px] font-medium uppercase tracking-[0.14em] text-white"
                      >
                        Confirm
                      </button>
                      <button
                        type="button"
                        onClick={() =>
                          void handleConfirm(
                            m.id,
                            m.pendingAction as AssistantPendingAction,
                            "REJECTED"
                          )
                        }
                        className="border border-[#252522]/25 px-3 py-1.5 text-[10px] uppercase tracking-[0.14em] text-[#252522]"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                )}

                {m.workflow && m.workflow.status === "AWAITING_APPROVAL" && !m.actionStatus && (
                  <div className="border-t border-[#EAE8E2] pt-2.5 space-y-2">
                    <p className="text-[11px] font-medium text-[#111111]">
                      Workflow Plan ({m.workflow.workflow_type.replace(/_/g, " ")})
                    </p>
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={async () => {
                          if (!m.workflow) return;
                          const upd = await commerceApi.approveWorkflow(
                            m.workflow.id,
                            m.workflow.payload_hash
                          );
                          setMessages((prev) =>
                            prev.map((msg) =>
                              msg.id === m.id
                                ? { ...msg, workflow: upd, actionStatus: `Workflow ${upd.status}` }
                                : msg
                            )
                          );
                        }}
                        className="bg-[#792F36] px-3 py-1.5 text-[10px] font-medium uppercase tracking-[0.14em] text-white"
                      >
                        Approve Plan
                      </button>
                      <button
                        type="button"
                        onClick={async () => {
                          if (!m.workflow) return;
                          const upd = await commerceApi.rejectWorkflow(m.workflow.id);
                          setMessages((prev) =>
                            prev.map((msg) =>
                              msg.id === m.id
                                ? { ...msg, workflow: upd, actionStatus: `Workflow ${upd.status}` }
                                : msg
                            )
                          );
                        }}
                        className="border border-[#252522]/25 px-3 py-1.5 text-[10px] uppercase tracking-[0.14em] text-[#252522]"
                      >
                        Reject
                      </button>
                    </div>
                  </div>
                )}

                {m.actionStatus && (
                  <p className="border-t border-[#EAE8E2] pt-2 text-[11px] font-medium text-[#792F36]">
                    {m.actionStatus}
                  </p>
                )}
              </div>
            ))}

            {loading && (
              <p className="text-[11px] uppercase tracking-[0.14em] text-[#888780]">
                Consulting AUREN specialists…
              </p>
            )}

            {error && (
              <div className="border border-[#792F36]/30 bg-[#792F36]/5 p-3 text-[#792F36]">
                {error}
              </div>
            )}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              void sendMessage(input);
            }}
            className="border-t border-[#EAE8E2] bg-white p-4"
          >
            <div className="flex gap-2">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask about fit, styling, or care…"
                data-testid="auren-assistant-input"
                className="flex-1 border border-[#EAE8E2] bg-[#F7F6F3] px-3 py-2 text-xs text-[#111111] focus:border-[#111111] focus:outline-none"
              />
              <button
                type="submit"
                disabled={loading || !input.trim()}
                data-testid="auren-assistant-send"
                className="bg-[#111111] px-4 py-2 text-[11px] font-medium uppercase tracking-[0.14em] text-[#F7F6F3] hover:bg-[#792F36] disabled:opacity-50"
              >
                Send
              </button>
            </div>
          </form>
        </div>
      )}
    </>
  );
}
