"use client";

import React, { useState } from "react";

import { commerceApi } from "@/lib/api-client";

export default function ContactPage() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [subject, setSubject] = useState("");
  const [message, setMessage] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [submittedId, setSubmittedId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const res = await commerceApi.submitContact({
        name,
        email,
        subject,
        message,
      });
      setSubmittedId(res.id);
      setName("");
      setEmail("");
      setSubject("");
      setMessage("");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to submit inquiry."
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="auren-container-editorial auren-page-py">
      <div className="border-b border-[#EAE8E2] pb-8">
        <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
          Client Services
        </p>
        <h1 className="mt-2 auren-h1 font-medium text-[#111111]">Contact</h1>
      </div>

      <div className="mt-10 grid grid-cols-1 gap-12 lg:grid-cols-12">
        <div className="space-y-6 text-xs leading-relaxed text-[#252522] lg:col-span-5">
          <div>
            <h2 className="font-semibold uppercase tracking-[0.14em] text-[#111111]">
              Atelier &amp; Showroom
            </h2>
            <p className="mt-2 text-[#888780]">
              Kala Ghoda, Fort, Mumbai 400001
              <br />
              Tuesday – Sunday, 11:00 – 19:30 IST
            </p>
          </div>
          <div>
            <h2 className="font-semibold uppercase tracking-[0.14em] text-[#111111]">
              Client Care
            </h2>
            <p className="mt-2 text-[#888780]">
              For sizing guidance, fabric care, or order assistance, submit an
              inquiry using the form.
            </p>
          </div>
        </div>

        <div className="lg:col-span-7">
          {submittedId ? (
            <div className="border border-[#EAE8E2] bg-[#EAE8E2]/40 p-6 text-xs text-[#252522]">
              <p className="font-semibold uppercase tracking-[0.14em] text-[#111111]">
                Inquiry Received
              </p>
              <p className="mt-2">
                Thank you for contacting AUREN. Reference ID:{" "}
                <span className="font-mono">{submittedId}</span>
              </p>
            </div>
          ) : null}

          {error ? (
            <p role="alert" className="mb-4 text-xs text-[#792F36]">
              {error}
            </p>
          ) : null}

          <form onSubmit={handleSubmit} className="mt-4 space-y-4">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className="block text-xs text-[#888780]">Name *</label>
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="mt-1.5 w-full border border-[#252522]/25 bg-transparent px-3 py-2.5 text-sm focus:border-[#111111] focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-xs text-[#888780]">Email *</label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="mt-1.5 w-full border border-[#252522]/25 bg-transparent px-3 py-2.5 text-sm focus:border-[#111111] focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs text-[#888780]">Subject *</label>
              <input
                type="text"
                required
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                className="mt-1.5 w-full border border-[#252522]/25 bg-transparent px-3 py-2.5 text-sm focus:border-[#111111] focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs text-[#888780]">
                Message (min 10 characters) *
              </label>
              <textarea
                rows={5}
                required
                minLength={10}
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                className="mt-1.5 w-full border border-[#252522]/25 bg-transparent px-3 py-2.5 text-sm focus:border-[#111111] focus:outline-none"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="border border-[#111111] bg-[#111111] px-6 py-3.5 text-xs font-medium uppercase tracking-[0.16em] text-[#F7F6F3] hover:bg-[#252522] disabled:opacity-50"
            >
              {submitting ? "Sending..." : "Send Inquiry"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
