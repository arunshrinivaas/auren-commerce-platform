"use client";

import { CheckCircle2, Flag, Star, ThumbsUp } from "lucide-react";
import React, { useCallback, useEffect, useState } from "react";

import { commerceApi } from "@/lib/api-client";
import type {
  ProductQuestion,
  ProductReview,
  ProductReviewSummary,
} from "@/types/commerce";

interface ReviewsAndQuestionsProps {
  productName: string;
  productSlug: string;
  isComingSoon?: boolean;
  reviewSummary?: ProductReviewSummary | null;
  questions?: ProductQuestion[];
}

const FIT_LABELS: Record<string, string> = {
  RUNS_SMALL: "Runs Small",
  TRUE_TO_SIZE: "True to Size",
  RUNS_LARGE: "Runs Large",
};

export function ReviewsAndQuestions({
  productName,
  productSlug,
  isComingSoon = false,
  reviewSummary: initialSummary = null,
  questions = [],
}: ReviewsAndQuestionsProps) {
  const [activeTab, setActiveTab] = useState<"reviews" | "questions">("reviews");
  const [summary, setSummary] = useState<ProductReviewSummary | null>(initialSummary);
  const [reviewSort, setReviewSort] = useState<string>("recent");
  const [verifiedOnly, setVerifiedOnly] = useState<boolean>(false);
  const [ratingFilter, setRatingFilter] = useState<number | null>(null);
  const [page, setPage] = useState<number>(1);
  const [loading, setLoading] = useState<boolean>(false);

  // Review composer state
  const [showComposer, setShowComposer] = useState<boolean>(false);
  const [rating, setRating] = useState<number>(5);
  const [title, setTitle] = useState<string>("");
  const [body, setBody] = useState<string>("");
  const [fitFeedback, setFitFeedback] = useState<"RUNS_SMALL" | "TRUE_TO_SIZE" | "RUNS_LARGE">("TRUE_TO_SIZE");
  const [qualityRating, setQualityRating] = useState<number>(5);
  const [fitRating, setFitRating] = useState<number>(5);
  const [comfortRating, setComfortRating] = useState<number>(5);
  const [valueRating, setValueRating] = useState<number>(5);
  const [photoFile, setPhotoFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [feedbackMsg, setFeedbackMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Edit state
  const [editingReviewId, setEditingReviewId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState<string>("");
  const [editBody, setEditBody] = useState<string>("");

  const [questionInput, setQuestionInput] = useState<string>("");
  const [submittedQuestion, setSubmittedQuestion] = useState<string | null>(null);

  const loadReviews = useCallback(
    async (nextPage = page, nextSort = reviewSort, nextVerified = verifiedOnly, nextRating = ratingFilter) => {
      if (isComingSoon) return;
      setLoading(true);
      try {
        const res = await commerceApi.getProductReviews(productSlug, {
          sort: nextSort,
          verified_only: nextVerified,
          rating: nextRating ?? undefined,
          page: nextPage,
        });
        setSummary(res);
      } catch {
        // Keep last rendered summary on transient error
      } finally {
        setLoading(false);
      }
    },
    [isComingSoon, page, productSlug, ratingFilter, reviewSort, verifiedOnly]
  );

  useEffect(() => {
    if (isComingSoon) return;
    let active = true;
    commerceApi
      .getProductReviews(productSlug, {
        sort: reviewSort,
        verified_only: verifiedOnly,
        rating: ratingFilter ?? undefined,
        page,
      })
      .then((res) => {
        if (active) setSummary(res);
      })
      .catch(() => {
        // Keep last rendered summary
      });
    return () => {
      active = false;
    };
  }, [isComingSoon, page, productSlug, ratingFilter, reviewSort, verifiedOnly]);

  if (isComingSoon) {
    return (
      <section
        aria-labelledby="reviews-questions-heading"
        className="mt-20 border-t border-[#EAE8E2] pt-14"
        data-testid="reviews-empty-state"
      >
        <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
          Customer Trust &amp; Feedback
        </p>
        <h2 id="reviews-questions-heading" className="mt-2 text-2xl font-medium text-[#111111]">
          Reviews
        </h2>
        <div className="mt-6 border border-[#EAE8E2] bg-[#EAE8E2]/30 p-6 text-xs text-[#252522]">
          Be the first to share your experience once this piece is available for order.
        </div>
      </section>
    );
  }

  const totalReviews = summary?.genuine_review_count ?? summary?.total_reviews ?? 0;
  const averageRating = summary?.genuine_review_average ?? summary?.average_rating ?? null;
  const distribution = summary?.distribution ?? { 5: 0, 4: 0, 3: 0, 2: 0, 1: 0 };
  const reviews: ProductReview[] = (summary?.reviews ?? []).filter(
    (r) => !r.is_demo && r.review_origin !== "SYNTHETIC_DEMO"
  );
  const eligibility = summary?.viewer_eligibility ?? null;

  async function handleSubmitReview(e: React.FormEvent) {
    e.preventDefault();
    setErrorMsg(null);
    setFeedbackMsg(null);
    setSubmitting(true);
    try {
      const created = await commerceApi.createProductReview(productSlug, {
        rating,
        title,
        body,
        fit_feedback: fitFeedback,
        attributes: {
          quality_rating: qualityRating,
          fit_rating: fitRating,
          comfort_rating: comfortRating,
          value_rating: valueRating,
        },
      });
      if (photoFile) {
        const fd = new FormData();
        fd.append("file", photoFile);
        await fetch(`/api/commerce/reviews/${encodeURIComponent(created.id)}/media`, {
          method: "POST",
          body: fd,
        });
      }
      setTitle("");
      setBody("");
      setPhotoFile(null);
      setShowComposer(false);
      setFeedbackMsg(
        photoFile
          ? "Review published. Uploaded photo is pending moderation."
          : "Your verified review has been published."
      );
      await loadReviews(1, reviewSort, verifiedOnly, ratingFilter);
      setPage(1);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Unable to submit review.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleSaveEdit(reviewId: string) {
    setErrorMsg(null);
    try {
      await commerceApi.updateProductReview(reviewId, {
        title: editTitle,
        body: editBody,
      });
      setEditingReviewId(null);
      await loadReviews(page, reviewSort, verifiedOnly, ratingFilter);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Unable to update review.");
    }
  }

  async function handleHelpfulVote(reviewId: string) {
    setErrorMsg(null);
    try {
      await commerceApi.voteReviewHelpful(reviewId);
      await loadReviews(page, reviewSort, verifiedOnly, ratingFilter);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Sign in to vote helpful.");
    }
  }

  async function handleReport(reviewId: string) {
    setErrorMsg(null);
    try {
      await commerceApi.reportReview(reviewId, "OTHER", "Flagged from storefront");
      setFeedbackMsg("Thank you. This review has been flagged for moderator review.");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Unable to report review.");
    }
  }

  function handleQuestionSubmit(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = questionInput.trim();
    if (!trimmed) return;
    setSubmittedQuestion(trimmed);
    setQuestionInput("");
  }

  const fitTotal =
    (summary?.fit_breakdown.RUNS_SMALL ?? 0) +
    (summary?.fit_breakdown.TRUE_TO_SIZE ?? 0) +
    (summary?.fit_breakdown.RUNS_LARGE ?? 0);

  return (
    <section
      aria-labelledby="reviews-questions-heading"
      className="mt-20 border-t border-[#EAE8E2] pt-14"
      data-testid="reviews-section"
    >
      <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
            Garment Feedback &amp; Inquiries
          </p>
          <h2 id="reviews-questions-heading" className="mt-2 text-2xl font-medium text-[#111111]">
            Reviews &amp; Questions
          </h2>
        </div>

        <div className="flex border-b border-[#EAE8E2]" role="tablist">
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === "reviews"}
            onClick={() => setActiveTab("reviews")}
            className={`px-5 py-2.5 text-xs font-medium uppercase tracking-[0.14em] transition-colors ${
              activeTab === "reviews"
                ? "border-b-2 border-[#111111] text-[#111111]"
                : "text-[#888780] hover:text-[#252522]"
            }`}
          >
            Customer Reviews ({totalReviews})
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === "questions"}
            onClick={() => setActiveTab("questions")}
            className={`px-5 py-2.5 text-xs font-medium uppercase tracking-[0.14em] transition-colors ${
              activeTab === "questions"
                ? "border-b-2 border-[#111111] text-[#111111]"
                : "text-[#888780] hover:text-[#252522]"
            }`}
          >
            Questions &amp; Answers ({questions.length})
          </button>
        </div>
      </div>

      {activeTab === "reviews" ? (
        <div className="mt-10 grid grid-cols-1 gap-10 lg:grid-cols-12">
          {/* Left Column: Summary, Distribution, Attributes & Fit Insights */}
          <div className="lg:col-span-4 space-y-6 border-b border-[#EAE8E2] pb-8 lg:border-b-0 lg:border-r lg:pb-0 lg:pr-8">
            <div>
              {averageRating !== null ? (
                <p className="text-4xl font-medium tracking-tight text-[#111111]">
                  {averageRating.toFixed(1)}
                </p>
              ) : null}
              <p className="mt-1 text-xs uppercase tracking-[0.14em] text-[#888780]">
                {totalReviews > 0
                  ? `Based on ${totalReviews} verified ${totalReviews === 1 ? "review" : "reviews"}`
                  : "Be the first to share your experience."}
              </p>
            </div>

            <div className="space-y-2">
              {[5, 4, 3, 2, 1].map((star) => {
                const count = distribution[star] ?? 0;
                const pct = totalReviews > 0 ? Math.round((count / totalReviews) * 100) : 0;
                const active = ratingFilter === star;
                return (
                  <button
                    key={star}
                    type="button"
                    onClick={() => {
                      setRatingFilter(active ? null : star);
                      setPage(1);
                    }}
                    className={`flex w-full items-center gap-3 text-xs transition-opacity ${
                      active ? "font-medium text-[#111111]" : "text-[#252522] hover:opacity-80"
                    }`}
                  >
                    <span className="w-10 text-left">{star} ★</span>
                    <div className="h-1.5 flex-1 bg-[#EAE8E2]">
                      <div className="h-full bg-[#252522]" style={{ width: `${pct}%` }} />
                    </div>
                    <span className="w-8 text-right text-[#888780]">{count}</span>
                  </button>
                );
              })}
            </div>

            {summary && totalReviews > 0 ? (
              <div className="space-y-4 border-t border-[#EAE8E2] pt-5 text-xs">
                <div className="grid grid-cols-2 gap-3">
                  {(summary.category_attribute_averages &&
                  Object.keys(summary.category_attribute_averages).length > 0
                    ? Object.entries(summary.category_attribute_averages).map(([k, v]) => [
                        k.replace(/_/g, " "),
                        v,
                      ])
                    : [
                        ["Quality", summary.attribute_averages.quality],
                        ["Fit", summary.attribute_averages.fit],
                        ["Comfort", summary.attribute_averages.comfort],
                        ["Value", summary.attribute_averages.value],
                      ]
                  ).map(([label, val]) => (
                    <div key={String(label)} className="border border-[#EAE8E2] p-2.5">
                      <p className="text-[10px] uppercase tracking-[0.14em] text-[#888780]">{label}</p>
                      <p className="mt-1 font-medium text-[#111111]">
                        {val !== null && val !== undefined ? `${Number(val).toFixed(1)} / 5` : "—"}
                      </p>
                    </div>
                  ))}
                </div>

                {fitTotal > 0 ? (
                  <div className="border border-[#EAE8E2] p-3 space-y-1.5">
                    <p className="text-[10px] uppercase tracking-[0.14em] text-[#888780]">
                      Customer Fit Consensus
                    </p>
                    <div className="flex justify-between text-[11px] text-[#252522]">
                      <span>Small ({summary.fit_breakdown.RUNS_SMALL})</span>
                      <span>True ({summary.fit_breakdown.TRUE_TO_SIZE})</span>
                      <span>Large ({summary.fit_breakdown.RUNS_LARGE})</span>
                    </div>
                  </div>
                ) : null}
              </div>
            ) : null}

            {/* Write a Review Eligibility CTA */}
            <div className="border-t border-[#EAE8E2] pt-5">
              {eligibility?.can_review ? (
                <button
                  type="button"
                  onClick={() => setShowComposer((v) => !v)}
                  className="w-full border border-[#111111] bg-[#111111] py-3 text-xs font-medium uppercase tracking-[0.16em] text-[#F7F6F3] hover:bg-[#252522]"
                >
                  {showComposer ? "Cancel Review" : "Write a Verified Review"}
                </button>
              ) : (
                <p className="text-xs leading-relaxed text-[#888780]">
                  {eligibility?.reason ||
                    "Only customers with a completed purchase of this item may submit a verified review."}
                </p>
              )}
            </div>
          </div>

          {/* Right Column: Filters, Composer & Review List */}
          <div className="lg:col-span-8 space-y-6">
            {feedbackMsg ? (
              <div className="border border-[#252522]/25 bg-[#EAE8E2]/50 p-3 text-xs text-[#111111]">
                {feedbackMsg}
              </div>
            ) : null}
            {errorMsg ? (
              <div role="alert" className="border border-[#792F36]/30 bg-[#792F36]/10 p-3 text-xs text-[#792F36]">
                {errorMsg}
              </div>
            ) : null}

            {showComposer ? (
              <form onSubmit={handleSubmitReview} className="border border-[#252522]/20 bg-[#EAE8E2]/25 p-5 space-y-4">
                <p className="text-xs font-medium uppercase tracking-[0.14em] text-[#111111]">
                  Submit Verified Review for {productName}
                </p>
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <div>
                    <label className="block text-[11px] uppercase tracking-[0.12em] text-[#888780]">
                      Overall Rating (1–5)
                    </label>
                    <select
                      value={rating}
                      onChange={(e) => setRating(Number(e.target.value))}
                      className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2 text-xs"
                    >
                      {[5, 4, 3, 2, 1].map((n) => (
                        <option key={n} value={n}>{n} Stars</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-[11px] uppercase tracking-[0.12em] text-[#888780]">
                      Fit Feedback
                    </label>
                    <select
                      value={fitFeedback}
                      onChange={(e) => setFitFeedback(e.target.value as "RUNS_SMALL" | "TRUE_TO_SIZE" | "RUNS_LARGE")}
                      className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2 text-xs"
                    >
                      <option value="RUNS_SMALL">Runs Small</option>
                      <option value="TRUE_TO_SIZE">True to Size</option>
                      <option value="RUNS_LARGE">Runs Large</option>
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                  {[
                    ["Quality", qualityRating, setQualityRating],
                    ["Fit", fitRating, setFitRating],
                    ["Comfort", comfortRating, setComfortRating],
                    ["Value", valueRating, setValueRating],
                  ].map(([lbl, val, setter]) => (
                    <div key={String(lbl)}>
                      <label className="block text-[10px] uppercase tracking-[0.12em] text-[#888780]">{String(lbl)}</label>
                      <select
                        value={val as number}
                        onChange={(e) => (setter as (n: number) => void)(Number(e.target.value))}
                        className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-2 py-1.5 text-xs"
                      >
                        {[5, 4, 3, 2, 1].map((n) => (
                          <option key={n} value={n}>{n}/5</option>
                        ))}
                      </select>
                    </div>
                  ))}
                </div>

                <input
                  type="text"
                  required
                  minLength={2}
                  maxLength={160}
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="Review headline"
                  className="w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2 text-xs focus:border-[#111111] focus:outline-none"
                />
                <textarea
                  required
                  minLength={10}
                  maxLength={4000}
                  rows={4}
                  value={body}
                  onChange={(e) => setBody(e.target.value)}
                  placeholder="Share fabric weight, tailoring, fit, and wear impressions..."
                  className="w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2 text-xs focus:border-[#111111] focus:outline-none"
                />
                <div>
                  <label className="block text-[11px] uppercase tracking-[0.12em] text-[#888780]">
                    Optional Photo (JPEG/PNG, max 5MB, moderated before public display)
                  </label>
                  <input
                    type="file"
                    accept="image/jpeg,image/png"
                    onChange={(e) => setPhotoFile(e.target.files?.[0] ?? null)}
                    className="mt-1 text-xs text-[#252522]"
                  />
                </div>
                <button
                  type="submit"
                  disabled={submitting}
                  className="border border-[#111111] bg-[#111111] px-6 py-2.5 text-xs font-medium uppercase tracking-[0.14em] text-[#F7F6F3] hover:bg-[#252522] disabled:opacity-50"
                >
                  {submitting ? "Submitting..." : "Publish Review"}
                </button>
              </form>
            ) : null}

            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#EAE8E2] pb-4">
              <div className="flex items-center gap-4">
                <label className="flex items-center gap-2 text-xs text-[#252522]">
                  <input
                    type="checkbox"
                    checked={verifiedOnly}
                    onChange={(e) => {
                      setVerifiedOnly(e.target.checked);
                      setPage(1);
                    }}
                    className="accent-[#111111]"
                  />
                  <span>Verified Purchases Only</span>
                </label>
                {ratingFilter ? (
                  <button
                    type="button"
                    onClick={() => setRatingFilter(null)}
                    className="text-xs text-[#792F36] underline"
                  >
                    Clear {ratingFilter}★ filter
                  </button>
                ) : null}
              </div>

              <select
                aria-label="Sort reviews"
                value={reviewSort}
                onChange={(e) => {
                  setReviewSort(e.target.value);
                  setPage(1);
                }}
                className="border border-[#252522]/20 bg-[#F7F6F3] px-3 py-1.5 text-xs uppercase tracking-[0.12em] text-[#252522]"
              >
                <option value="recent">Sort: Most Recent</option>
                <option value="highest">Sort: Highest Rated</option>
                <option value="lowest">Sort: Lowest Rated</option>
                <option value="helpful">Sort: Most Helpful</option>
              </select>
            </div>

            {loading ? (
              <p className="py-6 text-xs text-[#888780]">Loading reviews...</p>
            ) : reviews.length === 0 ? (
              <div className="border border-[#EAE8E2] bg-[#EAE8E2]/25 p-8 text-center" data-testid="reviews-empty-state">
                <p className="text-sm font-medium text-[#111111]">
                  Be the first to share your experience.
                </p>
                <p className="mt-2 text-xs leading-relaxed text-[#888780] max-w-md mx-auto">
                  Verified customer reviews and fit impressions for {productName} will appear here once completed purchases are reviewed.
                </p>
              </div>
            ) : (
              <div className="divide-y divide-[#EAE8E2]">
                {reviews.map((review) => (
                  <article key={review.id} className="py-6 space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-3">
                        <div className="flex items-center gap-0.5 text-[#111111]">
                          {Array.from({ length: 5 }).map((_, i) => (
                            <Star
                              key={i}
                              className={`h-3.5 w-3.5 ${i < review.rating ? "fill-[#111111]" : "text-[#888780]/40"}`}
                            />
                          ))}
                        </div>
                        <span className="text-xs font-medium text-[#111111]">
                          {review.author_name}
                        </span>
                        {review.verified_purchase ? (
                          <span className="inline-flex items-center gap-1 text-[10px] uppercase tracking-[0.12em] text-[#252522]">
                            <CheckCircle2 className="h-3 w-3" /> Verified Purchase
                          </span>
                        ) : null}
                      </div>
                      <span className="text-[11px] text-[#888780]">
                        {new Date(review.created_at).toLocaleDateString()}
                        {review.edited_at ? " (Edited)" : ""}
                      </span>
                    </div>

                    {editingReviewId === review.id ? (
                      <div className="space-y-2 border border-[#EAE8E2] p-3">
                        <input
                          type="text"
                          value={editTitle}
                          onChange={(e) => setEditTitle(e.target.value)}
                          className="w-full border border-[#252522]/25 bg-[#F7F6F3] px-2.5 py-1.5 text-xs"
                        />
                        <textarea
                          rows={3}
                          value={editBody}
                          onChange={(e) => setEditBody(e.target.value)}
                          className="w-full border border-[#252522]/25 bg-[#F7F6F3] px-2.5 py-1.5 text-xs"
                        />
                        <div className="flex gap-2">
                          <button
                            type="button"
                            onClick={() => handleSaveEdit(review.id)}
                            className="border border-[#111111] bg-[#111111] px-4 py-1.5 text-[11px] uppercase tracking-[0.12em] text-[#F7F6F3]"
                          >
                            Save
                          </button>
                          <button
                            type="button"
                            onClick={() => setEditingReviewId(null)}
                            className="border border-[#252522]/30 px-4 py-1.5 text-[11px] uppercase tracking-[0.12em] text-[#252522]"
                          >
                            Cancel
                          </button>
                        </div>
                      </div>
                    ) : (
                      <>
                        <h3 className="text-sm font-medium text-[#111111]">{review.title}</h3>
                        <p className="text-xs leading-relaxed text-[#252522]">{review.body}</p>
                      </>
                    )}

                    {review.fit_feedback ? (
                      <p className="text-[11px] uppercase tracking-[0.12em] text-[#888780]">
                        Fit: <span className="text-[#111111]">{FIT_LABELS[review.fit_feedback] || review.fit_feedback}</span>
                      </p>
                    ) : null}

                    {review.media.length > 0 ? (
                      <div className="flex flex-wrap gap-2 pt-1">
                        {review.media.map((m) => (
                          <div key={m.id} className="relative h-20 w-20 overflow-hidden border border-[#EAE8E2] bg-[#EAE8E2]">
                            <img
                              src={`/api/commerce${m.url.replace("/api/v1", "")}`}
                              alt={`Customer review photo for ${productName}`}
                              className="h-full w-full object-cover"
                            />
                          </div>
                        ))}
                      </div>
                    ) : null}

                    {review.auren_response ? (
                      <div className="border-l-2 border-[#111111] bg-[#EAE8E2]/35 pl-4 py-2.5 pr-3 text-xs">
                        <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-[#111111]">
                          AUREN Response
                        </p>
                        <p className="mt-1 text-[#252522]">{review.auren_response.body}</p>
                      </div>
                    ) : null}

                    <div className="flex flex-wrap items-center gap-4 pt-1 text-[11px] text-[#888780]">
                      <button
                        type="button"
                        onClick={() => handleHelpfulVote(review.id)}
                        className={`inline-flex items-center gap-1.5 hover:text-[#111111] ${
                          review.viewer_has_voted ? "font-medium text-[#111111]" : ""
                        }`}
                      >
                        <ThumbsUp className="h-3 w-3" />
                        <span>Helpful ({review.helpful_count})</span>
                      </button>
                      {review.is_owner ? (
                        <button
                          type="button"
                          onClick={() => {
                            setEditingReviewId(review.id);
                            setEditTitle(review.title);
                            setEditBody(review.body);
                          }}
                          className="hover:text-[#111111] underline"
                        >
                          Edit
                        </button>
                      ) : (
                        <button
                          type="button"
                          onClick={() => handleReport(review.id)}
                          className="inline-flex items-center gap-1 hover:text-[#792F36]"
                        >
                          <Flag className="h-3 w-3" /> Report
                        </button>
                      )}
                    </div>
                  </article>
                ))}
              </div>
            )}

            {summary && summary.total_pages > 1 ? (
              <div className="flex items-center justify-center gap-4 pt-4 text-xs uppercase tracking-[0.12em]">
                <button
                  type="button"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  className="border border-[#252522]/30 px-4 py-1.5 disabled:opacity-40"
                >
                  Previous
                </button>
                <span className="text-[#888780]">
                  Page {summary.page} of {summary.total_pages}
                </span>
                <button
                  type="button"
                  disabled={page >= summary.total_pages}
                  onClick={() => setPage((p) => p + 1)}
                  className="border border-[#252522]/30 px-4 py-1.5 disabled:opacity-40"
                >
                  Next
                </button>
              </div>
            ) : null}
          </div>
        </div>
      ) : (
        <div className="mt-10 grid grid-cols-1 gap-10 lg:grid-cols-12">
          <div className="lg:col-span-5">
            <h3 className="text-sm font-medium uppercase tracking-[0.14em] text-[#111111]">
              Ask About {productName}
            </h3>
            <p className="mt-2 text-xs leading-relaxed text-[#888780]">
              Have a question about garment weight, sizing, or fabric care? Submit an inquiry for our atelier team.
            </p>
            <form onSubmit={handleQuestionSubmit} className="mt-5 space-y-3">
              <textarea
                rows={3}
                value={questionInput}
                onChange={(e) => setQuestionInput(e.target.value)}
                placeholder="Ask about fit, measurements, or care..."
                className="w-full border border-[#252522]/25 bg-transparent p-3 text-sm text-[#252522] placeholder:text-[#888780] focus:border-[#111111] focus:outline-none"
              />
              <button
                type="submit"
                className="border border-[#111111] bg-[#111111] px-6 py-2.5 text-xs font-medium uppercase tracking-[0.16em] text-[#F7F6F3] transition-colors hover:bg-[#252522]"
              >
                Submit Question
              </button>
              {submittedQuestion ? (
                <p className="text-xs text-[#252522]">
                  Thank you — your question for <span className="font-medium">{productSlug}</span> has been noted.
                </p>
              ) : null}
            </form>
          </div>

          <div className="lg:col-span-7">
            <div className="border border-[#EAE8E2] bg-[#EAE8E2]/25 p-8 text-center">
              <p className="text-sm font-medium text-[#111111]">No customer questions yet</p>
              <p className="mt-2 text-xs text-[#888780]">
                Questions answered by the AUREN atelier team will appear here.
              </p>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
