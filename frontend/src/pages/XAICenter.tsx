import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Eye,
  Sparkles,
  ShieldCheck,
  BadgeCheck,
  Activity,
  Layers,
  FileCheck2,
} from "lucide-react";
import { fetchXaiDecisions, fetchXaiDecisionDetail, type XAIDecisionListItem } from "../api/xai";

const AGENT_FILTERS = ["ALL", "TRIAGE", "BED", "DOCTOR", "RESOURCE", "COORDINATOR"];

const AGENT_STYLE: Record<string, { color: string; bg: string; border: string }> = {
  TRIAGE: { color: "#22D3EE", bg: "rgba(34,211,238,0.1)", border: "rgba(34,211,238,0.3)" },
  BED: { color: "#3B82F6", bg: "rgba(59,130,246,0.1)", border: "rgba(59,130,246,0.3)" },
  DOCTOR: { color: "#10B981", bg: "rgba(16,185,129,0.1)", border: "rgba(16,185,129,0.3)" },
  RESOURCE: { color: "#F59E0B", bg: "rgba(245,158,11,0.1)", border: "rgba(245,158,11,0.3)" },
  COORDINATOR: { color: "#A78BFA", bg: "rgba(167,139,250,0.1)", border: "rgba(167,139,250,0.3)" },
};

const STATUS_COLOR: Record<string, string> = {
  APPROVED: "#10B981",
  PROPOSED: "#22D3EE",
  BLOCKED: "#EF4444",
  OVERRIDDEN: "#A78BFA",
};

export default function XAICenter() {
  const [agentFilter, setAgentFilter] = useState("ALL");
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const { data: decisions } = useQuery({
    queryKey: ["xai-decisions", agentFilter],
    queryFn: () => fetchXaiDecisions(30, agentFilter === "ALL" ? undefined : agentFilter),
    refetchInterval: 15000,
  });

  const activeId = selectedId ?? decisions?.[0]?.decision_id ?? null;

  const { data: detail, isLoading: detailLoading } = useQuery({
    queryKey: ["xai-decision-detail", activeId],
    queryFn: () => fetchXaiDecisionDetail(activeId as string),
    enabled: !!activeId,
  });

  const maxContribution = detail
    ? Math.max(1, ...detail.feature_contributions.map((c) => c.contribution))
    : 1;

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2 mb-2">
          <Sparkles className="w-4 h-4 text-cyan" />
          <span className="label-caps text-cyan">Deterministic Explainability</span>
        </div>
        <h1 className="font-display font-extrabold text-2xl text-ink tracking-tight">
          Explainable AI (XAI) Intelligence Center
        </h1>
        <p className="text-sm mt-1" style={{ color: "#8B96A5" }}>
          Inspect causal decision factors, safety checks, and clinical scoring rationales in real time
        </p>
      </div>

      <div className="grid grid-cols-12 gap-6">
        {/* Decision History List */}
        <section
          className="col-span-12 lg:col-span-5 rounded-2xl overflow-hidden flex flex-col max-h-[720px]"
          style={{ background: "rgba(17,22,29,0.8)", border: "1px solid rgba(255,255,255,0.06)" }}
        >
          <div className="p-4" style={{ borderBottom: "1px solid rgba(255,255,255,0.05)" }}>
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-display text-sm font-bold text-ink">Decisions Stream</h3>
              <span className="label-caps">{decisions?.length ?? 0} events</span>
            </div>
            <div className="flex flex-wrap gap-1">
              {AGENT_FILTERS.map((a) => (
                <button
                  key={a}
                  onClick={() => setAgentFilter(a)}
                  className="px-2.5 py-1 rounded-lg text-[10px] font-bold uppercase tracking-wider transition-all"
                  style={{
                    background: agentFilter === a ? "#22D3EE" : "rgba(255,255,255,0.03)",
                    color: agentFilter === a ? "#05070A" : "#8B96A5",
                    border: agentFilter === a ? "1px solid #22D3EE" : "1px solid rgba(255,255,255,0.06)",
                  }}
                >
                  {a}
                </button>
              ))}
            </div>
          </div>

          <div className="overflow-y-auto flex-1 divide-y divide-white/[0.04]">
            {(decisions ?? []).length === 0 && (
              <div className="p-12 text-center">
                <Layers className="w-8 h-8 mx-auto mb-3" style={{ color: "#55616E" }} />
                <p className="text-xs" style={{ color: "#55616E" }}>
                  No decisions found. Run an AI assessment on a patient to populate.
                </p>
              </div>
            )}
            {(decisions ?? []).map((d: XAIDecisionListItem) => {
              const style = AGENT_STYLE[d.agent_type] || AGENT_STYLE.TRIAGE;
              const isSelected = d.decision_id === activeId;
              return (
                <button
                  key={d.decision_id}
                  onClick={() => setSelectedId(d.decision_id)}
                  className="w-full text-left p-4 transition-all hover:bg-white/[0.02] flex flex-col gap-2"
                  style={{
                    background: isSelected ? "rgba(34,211,238,0.04)" : "transparent",
                    borderLeft: isSelected ? "2px solid #22D3EE" : "2px solid transparent",
                  }}
                >
                  <div className="flex items-center justify-between">
                    <span
                      className="px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider"
                      style={{ color: style.color, background: style.bg, border: `1px solid ${style.border}` }}
                    >
                      {d.agent_type}
                    </span>
                    <span className="text-[10px] font-mono" style={{ color: "#55616E" }}>
                      {new Date(d.created_at).toLocaleTimeString()}
                    </span>
                  </div>

                  <p className="text-xs leading-relaxed line-clamp-2" style={{ color: "#F4F7FA" }}>
                    {d.natural_language_summary}
                  </p>

                  <div className="flex items-center justify-between pt-1 text-[11px] font-mono">
                    <span style={{ color: "#8B96A5" }}>{d.patient_code}</span>
                    <span style={{ color: STATUS_COLOR[d.status] || "#8B96A5" }}>{d.status}</span>
                    <span className="font-bold" style={{ color: "#22D3EE" }}>
                      {Math.round(d.confidence * 100)}% conf
                    </span>
                  </div>
                </button>
              );
            })}
          </div>
        </section>

        {/* Detailed Explanation Panel */}
        <section
          className="col-span-12 lg:col-span-7 rounded-2xl p-6"
          style={{ background: "rgba(17,22,29,0.8)", border: "1px solid rgba(255,255,255,0.06)" }}
        >
          {!activeId && (
            <div className="py-28 text-center">
              <Eye className="w-8 h-8 mx-auto mb-3" style={{ color: "#55616E" }} />
              <p className="text-sm" style={{ color: "#8B96A5" }}>
                Select any decision on the left to inspect its complete explainability trace.
              </p>
            </div>
          )}

          {activeId && detailLoading && (
            <div className="py-28 text-center">
              <div className="w-6 h-6 border-2 border-cyan border-t-transparent rounded-full animate-spin mx-auto mb-3" />
              <p className="text-sm" style={{ color: "#8B96A5" }}>Generating explainability breakdown…</p>
            </div>
          )}

          {detail && (
            <div className="space-y-6">
              {/* Top Banner */}
              <div className="flex items-start justify-between pb-5 border-b border-white/[0.06]">
                <div>
                  <div className="flex items-center gap-2 mb-2">
                    <span
                      className="px-2.5 py-1 rounded-md text-[10px] font-bold uppercase tracking-wider"
                      style={{
                        color: AGENT_STYLE[detail.agent_type]?.color || "#22D3EE",
                        background: AGENT_STYLE[detail.agent_type]?.bg || "rgba(34,211,238,0.1)",
                        border: `1px solid ${AGENT_STYLE[detail.agent_type]?.border || "rgba(34,211,238,0.3)"}`,
                      }}
                    >
                      {detail.agent_type}
                    </span>
                    <span className="label-caps">{detail.patient_code}</span>
                  </div>
                  <p className="text-xs" style={{ color: "#8B96A5" }}>
                    Recorded on {new Date(detail.created_at).toLocaleString()}
                  </p>
                </div>
                <div className="text-right">
                  <span className="label-caps block mb-1">Confidence Score</span>
                  <span className="font-display font-extrabold text-2xl" style={{ color: "#22D3EE" }}>
                    {Math.round(detail.confidence * 100)}%
                  </span>
                </div>
              </div>

              {/* Natural language summary box */}
              <div
                className="p-4 rounded-xl"
                style={{
                  background: "rgba(34,211,238,0.04)",
                  border: "1px solid rgba(34,211,238,0.15)",
                }}
              >
                <div className="flex items-center gap-2 mb-2">
                  <Sparkles className="w-4 h-4 text-cyan" />
                  <span className="label-caps text-cyan">Causal Explanation</span>
                </div>
                <p className="text-sm leading-relaxed" style={{ color: "#F4F7FA" }}>
                  {detail.natural_language_summary}
                </p>
              </div>

              {/* Feature contributions */}
              {detail.feature_contributions.length > 0 && (
                <div>
                  <div className="flex items-center gap-2 mb-3">
                    <Activity className="w-4 h-4 text-violet-soft" />
                    <span className="label-caps">Feature Attribution Weights</span>
                  </div>
                  <div className="space-y-3">
                    {[...detail.feature_contributions]
                      .sort((a, b) => b.contribution - a.contribution)
                      .map((c, i) => (
                        <div key={i} className="space-y-1">
                          <div className="flex items-center justify-between text-xs">
                            <span style={{ color: "#F4F7FA" }}>{c.factor}</span>
                            <span className="font-mono font-bold" style={{ color: "#F59E0B" }}>
                              +{c.contribution}
                            </span>
                          </div>
                          <div className="progress-track">
                            <div
                              className="progress-fill"
                              style={{ width: `${(c.contribution / maxContribution) * 100}%` }}
                            />
                          </div>
                        </div>
                      ))}
                  </div>
                </div>
              )}

              {/* Raw reasons fallback */}
              {detail.feature_contributions.length === 0 && detail.reasons.length > 0 && (
                <div>
                  <span className="label-caps block mb-2">Evaluation Logic Factors</span>
                  <ul className="space-y-2">
                    {detail.reasons.map((r, i) => (
                      <li
                        key={i}
                        className="text-xs p-3 rounded-lg flex items-start gap-2"
                        style={{ background: "rgba(255,255,255,0.02)", border: "1px solid rgba(255,255,255,0.06)", color: "#F4F7FA" }}
                      >
                        <span className="text-cyan font-bold">•</span>
                        <span>{r}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Safety checks */}
              <div>
                <div className="flex items-center gap-2 mb-3">
                  <ShieldCheck className="w-4 h-4 text-critical" />
                  <span className="label-caps">Safety Guardrail Interventions</span>
                </div>
                {detail.safety_touchpoints.length === 0 ? (
                  <div
                    className="p-3.5 rounded-xl flex items-center gap-3 text-xs"
                    style={{ background: "rgba(16,185,129,0.06)", border: "1px solid rgba(16,185,129,0.2)", color: "#10B981" }}
                  >
                    <BadgeCheck className="w-4 h-4 flex-shrink-0" />
                    <span>No safety guardrail triggers — decision cleared with 0 constraints violated.</span>
                  </div>
                ) : (
                  <div className="space-y-2">
                    {detail.safety_touchpoints.map((t, i) => (
                      <div
                        key={i}
                        className="p-3 rounded-xl text-xs space-y-1"
                        style={{ background: "rgba(239,68,68,0.06)", border: "1px solid rgba(239,68,68,0.2)" }}
                      >
                        <p className="font-bold uppercase tracking-wider text-critical text-[10px]">
                          {t.rule_code ? `${t.rule_code} · ` : ""}{t.event_type}
                        </p>
                        <p style={{ color: "#8B96A5" }}>{t.reason}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Coordinator Decision */}
              {detail.coordinator_decision && (
                <div
                  className="p-4 rounded-xl"
                  style={{ background: "rgba(124,58,237,0.06)", border: "1px solid rgba(124,58,237,0.2)" }}
                >
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <FileCheck2 className="w-4 h-4" style={{ color: "#A78BFA" }} />
                      <span className="label-caps" style={{ color: "#A78BFA" }}>Coordinator Reconciliation</span>
                    </div>
                    <span
                      className="text-xs font-bold font-mono"
                      style={{ color: STATUS_COLOR[detail.coordinator_decision.status] || "#A78BFA" }}
                    >
                      {detail.coordinator_decision.status}
                    </span>
                  </div>
                  <p className="text-xs leading-relaxed" style={{ color: "#F4F7FA" }}>
                    {detail.coordinator_decision.natural_language_summary}
                  </p>
                </div>
              )}

              {/* Engine metadata footer */}
              <div
                className="pt-4 border-t border-white/[0.06] flex items-center justify-between text-[11px] font-mono"
                style={{ color: "#55616E" }}
              >
                <span>Method: {detail.method}</span>
                <span>Version: {detail.model_version}</span>
              </div>
            </div>
          )}
        </section>
      </div>

      <p className="text-[10px] uppercase tracking-widest text-center" style={{ color: "rgba(85,97,110,0.6)" }}>
        Research Simulation Prototype — Deterministic causal reasoning engine
      </p>
    </div>
  );
}
