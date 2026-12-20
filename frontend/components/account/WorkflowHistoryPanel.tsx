"use client";

import React, { useEffect, useState } from "react";

import { commerceApi } from "@/lib/api-client";
import type { CommerceWorkflow, WorkflowType } from "@/types/commerce";

export function WorkflowHistoryPanel() {
  const [workflows, setWorkflows] = useState<CommerceWorkflow[]>([]);
  const [goal, setGoal] = useState("");
  const [wfType, setWfType] = useState<WorkflowType>("SHOPPING_LIST");
  const [budgetInr, setBudgetInr] = useState("15000");
  const [creating, setCreating] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    commerceApi
      .listWorkflows()
      .then((rows) => {
        if (!cancelled) setWorkflows(rows);
      })
      .catch(() => {
        if (!cancelled) setWorkflows([]);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    if (!goal.trim()) return;
    setCreating(true);
    setError(null);
    try {
      const created = await commerceApi.createWorkflow({
        workflow_type: wfType,
        goal_prompt: goal.trim(),
        budget_max_inr: budgetInr.trim() ? Number(budgetInr.trim()) : undefined,
      });
      setWorkflows((prev) => [created, ...prev]);
      setGoal("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not plan workflow.");
    } finally {
      setCreating(false);
    }
  }

  async function handleApprove(wf: CommerceWorkflow) {
    setBusyId(wf.id);
    setError(null);
    try {
      const updated = await commerceApi.approveWorkflow(wf.id, wf.payload_hash);
      setWorkflows((prev) => prev.map((w) => (w.id === wf.id ? updated : w)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Approval failed.");
    } finally {
      setBusyId(null);
    }
  }

  async function handleCancel(wfId: string) {
    setBusyId(wfId);
    setError(null);
    try {
      const updated = await commerceApi.cancelWorkflow(wfId);
      setWorkflows((prev) => prev.map((w) => (w.id === wfId ? updated : w)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Cancel failed.");
    } finally {
      setBusyId(null);
    }
  }

  async function handleResume(wfId: string) {
    setBusyId(wfId);
    setError(null);
    try {
      const updated = await commerceApi.resumeWorkflow(wfId);
      setWorkflows((prev) => prev.map((w) => (w.id === wfId ? updated : w)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Resume failed.");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div
      className="mt-8 border-t border-[#EAE8E2] pt-6"
      data-testid="account-workflows-panel"
    >
      <h3 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
        Planned Shopping &amp; Care Workflows
      </h3>
      <p className="mt-1.5 text-xs leading-relaxed text-[#888780]">
        Plan multi-step shopping lists, wardrobe outfits, or care reminders.
        Persistent actions execute only after your explicit approval.
      </p>

      {error && (
        <p className="mt-3 text-xs text-[#792F36]" role="alert">
          {error}
        </p>
      )}

      <form onSubmit={handleCreate} className="mt-4 space-y-2.5 text-xs">
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
          <select
            value={wfType}
            onChange={(e) => setWfType(e.target.value as WorkflowType)}
            data-testid="workflow-type-select"
            className="border border-[#252522]/25 bg-white px-3 py-2 text-xs text-[#111111]"
          >
            <option value="SHOPPING_LIST">Intelligent Shopping List</option>
            <option value="OUTFIT_PLANNING">Outfit Planning</option>
            <option value="PERSONAL_SHOPPING">Personal Shopping</option>
            <option value="CARE_REMINDER_PLAN">Care Reminder Plan</option>
          </select>
          <input
            type="number"
            min={0}
            value={budgetInr}
            onChange={(e) => setBudgetInr(e.target.value)}
            placeholder="Max budget (INR)"
            className="border border-[#252522]/25 bg-white px-3 py-2 text-xs text-[#111111]"
          />
        </div>
        <div className="flex gap-2">
          <input
            type="text"
            value={goal}
            onChange={(e) => setGoal(e.target.value)}
            placeholder="e.g. Build a smart casual shopping list under ₹15,000"
            data-testid="workflow-goal-input"
            className="flex-1 border border-[#252522]/25 bg-white px-3 py-2 text-xs text-[#111111]"
          />
          <button
            type="submit"
            disabled={creating || !goal.trim()}
            data-testid="workflow-plan-btn"
            className="bg-[#111111] px-4 py-2 text-[11px] font-medium uppercase tracking-[0.14em] text-[#F7F6F3] hover:bg-[#792F36] disabled:opacity-50"
          >
            {creating ? "Planning…" : "Plan"}
          </button>
        </div>
      </form>

      {workflows.length > 0 && (
        <ul className="mt-5 space-y-3" data-testid="workflow-list">
          {workflows.slice(0, 5).map((wf) => (
            <li
              key={wf.id}
              className="border border-[#EAE8E2] bg-[#F7F6F3] p-4 text-xs space-y-2"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-semibold text-[#111111]">
                  {wf.workflow_type.replace(/_/g, " ")}
                </span>
                <span
                  data-testid={`workflow-status-${wf.id}`}
                  className="border border-[#EAE8E2] bg-white px-2 py-0.5 text-[10px] uppercase tracking-[0.12em] text-[#792F36]"
                >
                  {wf.status}
                </span>
              </div>
              <p className="text-[#252522]">{wf.plan_summary}</p>
              <ul className="space-y-1 text-[11px] text-[#5A5852]">
                {wf.steps.map((st) => (
                  <li key={st.id}>
                    {st.step_index + 1}. {st.title} — <strong>{st.status}</strong>
                  </li>
                ))}
              </ul>
              <div className="flex flex-wrap gap-2 pt-1">
                {wf.status === "AWAITING_APPROVAL" && (
                  <>
                    <button
                      type="button"
                      disabled={busyId === wf.id}
                      onClick={() => void handleApprove(wf)}
                      data-testid={`workflow-approve-${wf.id}`}
                      className="bg-[#792F36] px-3 py-1.5 text-[10px] font-medium uppercase tracking-[0.14em] text-white disabled:opacity-50"
                    >
                      Approve &amp; Execute
                    </button>
                    <button
                      type="button"
                      disabled={busyId === wf.id}
                      onClick={() => void handleCancel(wf.id)}
                      className="border border-[#252522]/25 px-3 py-1.5 text-[10px] uppercase tracking-[0.14em] text-[#252522]"
                    >
                      Cancel
                    </button>
                  </>
                )}
                {(wf.status === "PARTIALLY_COMPLETED" || wf.status === "FAILED") && (
                  <button
                    type="button"
                    disabled={busyId === wf.id}
                    onClick={() => void handleResume(wf.id)}
                    className="border border-[#111111] px-3 py-1.5 text-[10px] font-medium uppercase tracking-[0.14em] text-[#111111]"
                  >
                    Resume
                  </button>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
