import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Brain,
  Zap,
  ShieldCheck,
  PlayCircle,
  History,
  CheckCircle2,
  Cpu,
} from "lucide-react";
import {
  fetchRLPolicy,
  trainRLPolicy,
  fetchRLRecommendation,
  fetchRLTransitions,
} from "../api/rl";
import { optimizeResources } from "../api/hospital";
import { useAuthStore } from "../stores/authStore";

const BUCKET_LABELS: Record<string, string[]> = {
  waiting_bucket: ["None waiting", "1–3 waiting", "4+ waiting"],
  critical_bucket: ["No P1", "1 P1", "2+ P1"],
  icu_bucket: ["No ICU beds free", "Some ICU free", "Most/all ICU free"],
  doctor_bucket: ["No doctors free", "Some free", "Most/all free"],
  resource_bucket: ["Below threshold", "All nominal"],
};

const ACTION_LABELS: Record<string, string> = {
  PRIORITIZE_QUEUE: "Prioritize Queue",
  CHOOSE_ALLOCATION_STRATEGY: "Choose Allocation Strategy",
  RESERVE_RESOURCE: "Reserve Resource",
  REASSIGN_CAPACITY: "Reassign Capacity",
  ESCALATE: "Escalate",
};

export default function RLEngine() {
  const queryClient = useQueryClient();
  const role = useAuthStore((s) => s.role);
  const canTrain = role === "HOSPITAL_ADMIN" || role === "RESEARCHER";
  const canApply = role === "HOSPITAL_ADMIN" || role === "OPERATIONS_MANAGER";

  const [episodes, setEpisodes] = useState(50);
  const [applyResult, setApplyResult] = useState<string | null>(null);

  const { data: policy } = useQuery({ queryKey: ["rl-policy"], queryFn: fetchRLPolicy });
  const { data: recommendation, refetch: refetchRecommendation } = useQuery({
    queryKey: ["rl-recommend"],
    queryFn: fetchRLRecommendation,
    refetchInterval: 15000,
  });
  const { data: transitions } = useQuery({
    queryKey: ["rl-transitions"],
    queryFn: () => fetchRLTransitions(25),
  });

  const trainMutation = useMutation({
    mutationFn: () => trainRLPolicy(episodes),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["rl-policy"] });
      queryClient.invalidateQueries({ queryKey: ["rl-transitions"] });
      refetchRecommendation();
    },
  });

  const applyMutation = useMutation({
    mutationFn: optimizeResources,
    onSuccess: (data) => {
      setApplyResult(
        `Applied: ${data.patients_reassessed} patient(s) reassessed, ${data.newly_admitted} admitted.`
      );
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      refetchRecommendation();
      setTimeout(() => setApplyResult(null), 7000);
    },
  });

  const rewardHistory = policy?.reward_history ?? [];
  const maxAbsReward = Math.max(1, ...rewardHistory.map((r) => Math.abs(r)));

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2 mb-2">
          <Brain className="w-4 h-4 text-violet-soft" />
          <span className="label-caps" style={{ color: "#A78BFA" }}>Adaptive Optimization</span>
        </div>
        <h1 className="font-display font-extrabold text-2xl text-ink tracking-tight">
          Reinforcement Learning (RL) Policy Engine
        </h1>
        <p className="text-sm mt-1" style={{ color: "#8B96A5" }}>
          Tabular Q-learning policy optimization on multi-agent hospital state representations
        </p>
      </div>

      <div className="grid grid-cols-12 gap-6">
        {/* Real-time Recommendation & Q-values */}
        <section
          className="col-span-12 lg:col-span-7 rounded-2xl p-6 flex flex-col gap-6"
          style={{ background: "rgba(17,22,29,0.8)", border: "1px solid rgba(255,255,255,0.06)" }}
        >
          <div className="flex items-center justify-between pb-4 border-b border-white/[0.06]">
            <div className="flex items-center gap-2">
              <Cpu className="w-4 h-4 text-cyan" />
              <h3 className="font-display text-sm font-bold text-ink">Active State & Policy Recommendation</h3>
            </div>
            {recommendation && (
              <span className="text-xs font-mono font-bold" style={{ color: "#22D3EE" }}>
                {Math.round(recommendation.confidence * 100)}% confidence
              </span>
            )}
          </div>

          {recommendation ? (
            <div className="space-y-6">
              {/* State buckets */}
              <div>
                <span className="label-caps block mb-2">Observed Environmental State Vector</span>
                <div className="grid grid-cols-5 gap-2">
                  {Object.entries(recommendation.state_breakdown).map(([key, value]) => (
                    <div
                      key={key}
                      className="p-2.5 rounded-xl text-center"
                      style={{ background: "rgba(255,255,255,0.02)", border: "1px solid rgba(255,255,255,0.06)" }}
                    >
                      <p className="text-[9px] uppercase tracking-wider text-muted mb-1 font-bold">
                        {key.replace("_bucket", "")}
                      </p>
                      <p className="text-xs font-medium text-ink truncate" title={BUCKET_LABELS[key]?.[value] ?? String(value)}>
                        {BUCKET_LABELS[key]?.[value] ?? value}
                      </p>
                    </div>
                  ))}
                </div>
              </div>

              {/* Recommended Action Card */}
              <div
                className="p-5 rounded-2xl"
                style={{
                  background: "rgba(124,58,237,0.06)",
                  border: "1px solid rgba(124,58,237,0.25)",
                }}
              >
                <span className="label-caps" style={{ color: "#A78BFA" }}>Recommended Action</span>
                <p className="text-2xl font-display font-bold text-ink mt-1 mb-4">
                  {ACTION_LABELS[recommendation.recommended_action] ?? recommendation.recommended_action}
                </p>

                {/* Q-values breakdown */}
                {recommendation.all_q_values && (
                  <div className="space-y-2.5 mb-5">
                    <span className="label-caps block text-[10px]" style={{ color: "#8B96A5" }}>
                      Q-Value Distribution by Action
                    </span>
                    {Object.entries(recommendation.all_q_values)
                      .sort((a, b) => b[1] - a[1])
                      .map(([action, q]) => (
                        <div key={action} className="flex items-center gap-3">
                          <span className="w-36 text-xs text-muted truncate">
                            {ACTION_LABELS[action] ?? action}
                          </span>
                          <div className="flex-1 progress-track">
                            <div
                              className="h-full rounded-full transition-all"
                              style={{
                                width: `${Math.min(100, (Math.abs(q) / Math.max(1, ...Object.values(recommendation.all_q_values ?? { x: 1 }).map(Math.abs))) * 100)}%`,
                                background: q >= 0 ? "#22D3EE" : "#EF4444",
                              }}
                            />
                          </div>
                          <span className="w-14 text-right text-xs font-mono font-bold" style={{ color: q >= 0 ? "#22D3EE" : "#EF4444" }}>
                            {q}
                          </span>
                        </div>
                      ))}
                  </div>
                )}

                {/* Safety Assurance */}
                <div
                  className="flex items-start gap-2.5 p-3 rounded-xl mb-4"
                  style={{ background: "rgba(34,211,238,0.04)", border: "1px solid rgba(34,211,238,0.15)" }}
                >
                  <ShieldCheck className="w-4 h-4 text-cyan shrink-0 mt-0.5" />
                  <p className="text-xs text-muted leading-relaxed">{recommendation.safety_note}</p>
                </div>

                {canApply && recommendation.applicable && (
                  <button
                    onClick={() => applyMutation.mutate()}
                    disabled={applyMutation.isPending}
                    className="btn-primary w-full py-3"
                  >
                    <Zap className="w-4 h-4" />
                    <span>{applyMutation.isPending ? "Executing Action…" : "Execute Policy Action"}</span>
                  </button>
                )}
                {!recommendation.applicable && (
                  <p className="text-xs text-muted text-center py-1">
                    Action requires manual hospital supervision in Multi-Agent Center.
                  </p>
                )}

                {applyResult && (
                  <p className="text-xs text-success mt-3 text-center flex items-center justify-center gap-1.5 font-medium">
                    <CheckCircle2 className="w-4 h-4" /> {applyResult}
                  </p>
                )}
              </div>
            </div>
          ) : (
            <div className="py-20 text-center text-sm text-muted">
              Loading environmental state observation…
            </div>
          )}
        </section>

        {/* Training Console */}
        <section className="col-span-12 lg:col-span-5 space-y-6">
          <div
            className="rounded-2xl p-6"
            style={{ background: "rgba(17,22,29,0.8)", border: "1px solid rgba(255,255,255,0.06)" }}
          >
            <div className="flex items-center gap-2 mb-5">
              <PlayCircle className="w-4 h-4 text-cyan" />
              <h3 className="font-display text-sm font-bold text-ink">Q-Table Policy Training</h3>
            </div>

            {/* Metrics */}
            <div className="grid grid-cols-3 gap-3 mb-5 text-center">
              <div className="p-3 rounded-xl" style={{ background: "rgba(255,255,255,0.02)", border: "1px solid rgba(255,255,255,0.06)" }}>
                <p className="font-display font-extrabold text-xl text-cyan">{policy?.episodes_trained ?? 0}</p>
                <p className="label-caps text-[9px] mt-0.5">Episodes</p>
              </div>
              <div className="p-3 rounded-xl" style={{ background: "rgba(255,255,255,0.02)", border: "1px solid rgba(255,255,255,0.06)" }}>
                <p className="font-display font-extrabold text-xl text-cyan">{policy?.total_transitions ?? 0}</p>
                <p className="label-caps text-[9px] mt-0.5">Transitions</p>
              </div>
              <div className="p-3 rounded-xl" style={{ background: "rgba(255,255,255,0.02)", border: "1px solid rgba(255,255,255,0.06)" }}>
                <p className="font-display font-extrabold text-xl text-cyan">{policy?.states_learned ?? 0}</p>
                <p className="label-caps text-[9px] mt-0.5">States</p>
              </div>
            </div>

            {/* Reward histogram */}
            {rewardHistory.length > 0 && (
              <div className="mb-5">
                <span className="label-caps block mb-2">Episode Reward Convergence</span>
                <div className="h-16 flex items-end gap-1 p-2 rounded-xl" style={{ background: "rgba(0,0,0,0.3)" }}>
                  {rewardHistory.map((r, i) => (
                    <div key={i} className="flex-1 h-full flex items-end" title={`Reward: ${r}`}>
                      <div
                        className="w-full rounded-sm"
                        style={{
                          height: `${Math.max(6, (Math.abs(r) / maxAbsReward) * 100)}%`,
                          background: r >= 0 ? "#22D3EE" : "#EF4444",
                        }}
                      />
                    </div>
                  ))}
                </div>
              </div>
            )}

            {canTrain ? (
              <div className="flex items-center gap-3">
                <input
                  type="number"
                  min={1}
                  max={500}
                  value={episodes}
                  onChange={(e) => setEpisodes(Number(e.target.value))}
                  className="field !w-24 text-center font-mono font-bold text-sm py-2.5"
                />
                <button
                  onClick={() => trainMutation.mutate()}
                  disabled={trainMutation.isPending}
                  className="btn-primary flex-1 py-2.5"
                >
                  {trainMutation.isPending ? "Simulating…" : `Run ${episodes} Episode(s)`}
                </button>
              </div>
            ) : (
              <p className="text-xs text-muted text-center">
                Training restricted to Hospital Administrators and Researchers.
              </p>
            )}
          </div>

          {/* Recent Transitions */}
          <div
            className="rounded-2xl p-6"
            style={{ background: "rgba(17,22,29,0.8)", border: "1px solid rgba(255,255,255,0.06)" }}
          >
            <div className="flex items-center gap-2 mb-4">
              <History className="w-4 h-4 text-muted" />
              <h4 className="font-display text-sm font-bold text-ink">Recent Transitions Trace</h4>
            </div>
            <div className="max-h-56 overflow-y-auto space-y-1.5 font-mono text-[10px]">
              {(transitions ?? []).length === 0 && (
                <p className="text-xs text-muted text-center py-6">
                  No transitions recorded yet. Run a training session above.
                </p>
              )}
              {(transitions ?? []).map((t, i) => (
                <div
                  key={i}
                  className="flex items-center justify-between p-2 rounded-lg"
                  style={{ background: "rgba(255,255,255,0.02)" }}
                >
                  <span style={{ color: "#55616E" }}>ep{t.episode}·s{t.step}</span>
                  <span style={{ color: "#F4F7FA" }} className="truncate max-w-[120px]">{t.state}</span>
                  <span style={{ color: "#A78BFA" }}>{t.action}</span>
                  <span style={{ color: t.reward >= 0 ? "#10B981" : "#EF4444" }} className="font-bold">
                    {t.reward >= 0 ? "+" : ""}{t.reward}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </section>
      </div>

      <p className="text-[10px] uppercase tracking-widest text-muted/60 text-center">
        Research Simulation Prototype — Tabular Q-learning policy with safety-first constraint validation.
      </p>
    </div>
  );
}
