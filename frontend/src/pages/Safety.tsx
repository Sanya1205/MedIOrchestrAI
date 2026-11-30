import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ShieldCheck, Wrench, Gavel, Shield, Plus, X, CheckCircle2 } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import {
  fetchSafetyRules,
  fetchSafetyEvents,
  fetchTrustScore,
  createSafetyRule,
  toggleSafetyRule,
  type SafetyEvent,
} from "../api/hospital";
import type { SafetyRule } from "../types";
import { useAuthStore } from "../stores/authStore";
import { staggerContainer, staggerItem } from "../design-system/animations";

const CATEGORY_STYLES: Record<string, { color: string; bg: string; border: string }> = {
  RESOURCE: { color: "#F59E0B", bg: "rgba(245,158,11,0.1)", border: "rgba(245,158,11,0.25)" },
  CLINICAL: { color: "#EF4444", bg: "rgba(239,68,68,0.1)", border: "rgba(239,68,68,0.25)" },
  AI_MODEL: { color: "#A78BFA", bg: "rgba(167,139,250,0.1)", border: "rgba(167,139,250,0.25)" },
  ETHICS: { color: "#22D3EE", bg: "rgba(34,211,238,0.1)", border: "rgba(34,211,238,0.25)" },
};

export default function Safety() {
  const { data: trust } = useQuery({ queryKey: ["trust-score"], queryFn: fetchTrustScore, refetchInterval: 20000 });
  const { data: rules } = useQuery({ queryKey: ["safety-rules"], queryFn: fetchSafetyRules });
  const { data: events } = useQuery({ queryKey: ["safety-events"], queryFn: () => fetchSafetyEvents(10) });
  const queryClient = useQueryClient();
  const role = useAuthStore((s) => s.role);
  const canManageRules = role === "HOSPITAL_ADMIN" || role === "CLINICAL_REVIEWER";

  const [showNewRule, setShowNewRule] = useState(false);
  const [newRuleName, setNewRuleName] = useState("");
  const [newRuleCategory, setNewRuleCategory] = useState("RESOURCE");

  const createMutation = useMutation({
    mutationFn: createSafetyRule,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["safety-rules"] });
      setShowNewRule(false);
      setNewRuleName("");
    },
  });

  const toggleMutation = useMutation({
    mutationFn: ({ id, active }: { id: string; active: boolean }) => toggleSafetyRule(id, active),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["safety-rules"] }),
  });

  const activeRules = (rules ?? []).filter((r: SafetyRule) => r.active).length;
  const totalTriggers = (rules ?? []).reduce((sum: number, r: SafetyRule) => sum + r.trigger_count, 0);

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-2">
            <ShieldCheck className="w-4 h-4 text-cyan" />
            <span className="label-caps text-cyan">Trust & Governance Engine</span>
          </div>
          <h1 className="font-display font-extrabold text-2xl text-ink tracking-tight">
            Safety Guardrails & Decision Governance
          </h1>
          <p className="text-sm mt-1" style={{ color: "#8B96A5" }}>
            Deterministic rule-based clinical safety verification and intervention tracking
          </p>
        </div>

        {canManageRules && (
          <button onClick={() => setShowNewRule(true)} className="btn-primary">
            <Plus className="w-4 h-4" />
            <span>Create Guardrail</span>
          </button>
        )}
      </div>

      {/* Trust Metrics */}
      <motion.div
        variants={staggerContainer}
        initial="hidden"
        animate="visible"
        className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4"
      >
        <motion.div variants={staggerItem} className="rounded-2xl p-5" style={{ background: "rgba(17,22,29,0.8)", border: "1px solid rgba(255,255,255,0.06)" }}>
          <div className="flex items-start justify-between mb-4">
            <span className="label-caps">Trust Index</span>
            <div className="w-7 h-7 rounded-lg flex items-center justify-center" style={{ background: "rgba(34,211,238,0.1)" }}>
              <ShieldCheck className="w-3.5 h-3.5 text-cyan" />
            </div>
          </div>
          <div className="font-display font-extrabold text-3xl text-ink leading-none">
            {trust?.trust_score ?? "—"}%
          </div>
          <div className="mt-4 progress-track">
            <div className="progress-fill" style={{ width: `${trust?.trust_score ?? 0}%` }} />
          </div>
        </motion.div>

        <motion.div variants={staggerItem} className="rounded-2xl p-5" style={{ background: "rgba(17,22,29,0.8)", border: "1px solid rgba(255,255,255,0.06)" }}>
          <div className="flex items-start justify-between mb-4">
            <span className="label-caps">Interventions</span>
            <div className="w-7 h-7 rounded-lg flex items-center justify-center" style={{ background: "rgba(167,139,250,0.1)" }}>
              <Wrench className="w-3.5 h-3.5 text-violet-soft" />
            </div>
          </div>
          <div className="font-display font-extrabold text-3xl text-ink leading-none">
            {trust?.safety_interventions ?? 0}
          </div>
          <p className="text-xs mt-2" style={{ color: "#8B96A5" }}>Blocked or overridden proposals</p>
        </motion.div>

        <motion.div variants={staggerItem} className="rounded-2xl p-5" style={{ background: "rgba(17,22,29,0.8)", border: "1px solid rgba(255,255,255,0.06)" }}>
          <div className="flex items-start justify-between mb-4">
            <span className="label-caps">Active Guardrails</span>
            <div className="w-7 h-7 rounded-lg flex items-center justify-center" style={{ background: "rgba(16,185,129,0.1)" }}>
              <Gavel className="w-3.5 h-3.5 text-success" />
            </div>
          </div>
          <div className="font-display font-extrabold text-3xl text-ink leading-none">
            {activeRules}
          </div>
          <p className="text-xs mt-2" style={{ color: "#8B96A5" }}>of {rules?.length ?? 0} total active rules</p>
        </motion.div>

        <motion.div variants={staggerItem} className="rounded-2xl p-5" style={{ background: "rgba(17,22,29,0.8)", border: "1px solid rgba(255,255,255,0.06)" }}>
          <div className="flex items-start justify-between mb-4">
            <span className="label-caps">Total Triggers</span>
            <div className="w-7 h-7 rounded-lg flex items-center justify-center" style={{ background: "rgba(239,68,68,0.1)" }}>
              <Shield className="w-3.5 h-3.5 text-critical" />
            </div>
          </div>
          <div className="font-display font-extrabold text-3xl leading-none text-critical">
            {totalTriggers}
          </div>
          <p className="text-xs mt-2" style={{ color: "#8B96A5" }}>Automated mitigation events</p>
        </motion.div>
      </motion.div>

      {/* Rules Table & Safety Events */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Safety Rules Table */}
        <section
          className="lg:col-span-2 rounded-2xl overflow-hidden"
          style={{ background: "rgba(17,22,29,0.8)", border: "1px solid rgba(255,255,255,0.06)" }}
        >
          <div className="p-4 flex items-center justify-between" style={{ borderBottom: "1px solid rgba(255,255,255,0.05)" }}>
            <h3 className="font-display text-sm font-bold text-ink">Active Rule Registry</h3>
            <span className="label-caps">{(rules ?? []).length} Registered</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr style={{ borderBottom: "1px solid rgba(255,255,255,0.05)" }}>
                  {["Code", "Rule Name", "Category", "Status", "Triggers"].map((h, i) => (
                    <th key={h} className={`px-5 py-3 label-caps ${i === 4 ? "text-right" : "text-left"}`}>
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.04]">
                {(rules ?? []).map((r: SafetyRule) => {
                  const catStyle = CATEGORY_STYLES[r.category] || CATEGORY_STYLES.RESOURCE;
                  return (
                    <tr key={r.id} className="hover:bg-white/[0.02] transition-colors">
                      <td className="px-5 py-3.5 font-mono text-xs font-bold text-cyan">{r.rule_code}</td>
                      <td className="px-5 py-3.5 font-medium text-xs text-ink">{r.name}</td>
                      <td className="px-5 py-3.5">
                        <span
                          className="px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider"
                          style={{ color: catStyle.color, background: catStyle.bg, border: `1px solid ${catStyle.border}` }}
                        >
                          {r.category}
                        </span>
                      </td>
                      <td className="px-5 py-3.5">
                        {canManageRules && !r.protected ? (
                          <button
                            onClick={() => toggleMutation.mutate({ id: r.id, active: !r.active })}
                            disabled={toggleMutation.isPending}
                            className="flex items-center gap-2 text-xs font-semibold hover:opacity-80 transition-opacity"
                          >
                            <span className="w-2 h-2 rounded-full" style={{ background: r.active ? "#10B981" : "#55616E" }} />
                            <span style={{ color: r.active ? "#10B981" : "#8B96A5" }}>{r.active ? "Active" : "Disabled"}</span>
                          </button>
                        ) : (
                          <span className="flex items-center gap-2 text-xs font-semibold">
                            <span className="w-2 h-2 rounded-full" style={{ background: r.active ? "#10B981" : "#55616E" }} />
                            <span style={{ color: r.active ? "#10B981" : "#8B96A5" }}>{r.active ? "Active" : "Disabled"}</span>
                          </span>
                        )}
                      </td>
                      <td className="px-5 py-3.5 text-right font-mono text-xs font-bold" style={{ color: "#F4F7FA" }}>
                        {r.trigger_count}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>

        {/* Recent Events Feed */}
        <section
          className="rounded-2xl p-5 flex flex-col"
          style={{ background: "rgba(17,22,29,0.8)", border: "1px solid rgba(255,255,255,0.06)" }}
        >
          <h3 className="font-display text-sm font-bold text-ink mb-4">Intervention Stream</h3>
          <div className="space-y-3 overflow-y-auto max-h-[500px]">
            {(events ?? []).length === 0 && (
              <div className="py-16 text-center">
                <CheckCircle2 className="w-8 h-8 mx-auto mb-3" style={{ color: "#10B981" }} />
                <p className="text-xs" style={{ color: "#8B96A5" }}>No safety violations recorded.</p>
              </div>
            )}
            {(events ?? []).map((e: SafetyEvent) => (
              <div
                key={e.id}
                className="p-3 rounded-xl space-y-1"
                style={{ background: "rgba(239,68,68,0.04)", border: "1px solid rgba(239,68,68,0.15)" }}
              >
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-bold uppercase tracking-wider text-critical">
                    {e.event_type}
                  </span>
                  {e.patient_id && (
                    <span className="text-[10px] font-mono" style={{ color: "#8B96A5" }}>
                      Patient #{e.patient_id.slice(0, 6)}
                    </span>
                  )}
                </div>
                <p className="text-xs leading-snug" style={{ color: "#F4F7FA" }}>{e.reason}</p>
              </div>
            ))}
          </div>
        </section>
      </div>

      {/* New Rule Modal */}
      <AnimatePresence>
        {showNewRule && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="absolute inset-0 bg-black/80 backdrop-blur-sm"
              onClick={() => setShowNewRule(false)}
            />
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              className="relative w-full max-w-md p-6 rounded-2xl z-10 space-y-5"
              style={{
                background: "rgba(17,22,29,0.98)",
                border: "1px solid rgba(255,255,255,0.08)",
                boxShadow: "0 24px 60px rgba(0,0,0,0.8)",
              }}
            >
              <div className="flex items-center justify-between">
                <h3 className="font-display text-lg font-bold text-ink">New Safety Guardrail</h3>
                <button onClick={() => setShowNewRule(false)} className="text-muted hover:text-ink">
                  <X className="w-5 h-5" />
                </button>
              </div>

              <form
                className="space-y-4"
                onSubmit={(e) => {
                  e.preventDefault();
                  if (newRuleName.trim().length < 3) return;
                  createMutation.mutate({ name: newRuleName.trim(), category: newRuleCategory });
                }}
              >
                <div className="space-y-1.5">
                  <label className="label-caps">Rule Name</label>
                  <input
                    className="field"
                    value={newRuleName}
                    onChange={(e) => setNewRuleName(e.target.value)}
                    placeholder="e.g. Weekend Elective Overload Guard"
                    minLength={3}
                    maxLength={120}
                    required
                  />
                </div>

                <div className="space-y-1.5">
                  <label className="label-caps">Category</label>
                  <select
                    className="field"
                    value={newRuleCategory}
                    onChange={(e) => setNewRuleCategory(e.target.value)}
                  >
                    <option value="RESOURCE">Resource</option>
                    <option value="CLINICAL">Clinical</option>
                    <option value="AI_MODEL">AI Model</option>
                    <option value="ETHICS">Ethics</option>
                  </select>
                </div>

                <p className="text-xs" style={{ color: "#8B96A5" }}>
                  New rules initialize as Active. They are hospital-scoped and evaluate on every agent proposal.
                </p>

                <div className="flex justify-end gap-3 pt-2">
                  <button type="button" onClick={() => setShowNewRule(false)} className="btn-secondary">
                    Cancel
                  </button>
                  <button type="submit" disabled={createMutation.isPending} className="btn-primary">
                    {createMutation.isPending ? "Creating…" : "Save Guardrail"}
                  </button>
                </div>
              </form>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </div>
  );
}
