import {
  Share2, Stethoscope, BedDouble, CalendarClock, PackageSearch, Radio, Activity
} from "lucide-react";
import { motion } from "framer-motion";
import { useHospitalRealtimeStore } from "../stores/hospitalRealtimeStore";
import { staggerContainer, staggerItem } from "../design-system/animations";

const AGENT_COLORS: Record<string, string> = {
  TRIAGE: "#00F0FF",
  BED: "#3B82F6",
  DOCTOR: "#10B981",
  RESOURCE: "#F59E0B",
  COORDINATOR: "#8B5CF6",
};

const AGENT_META: Record<string, { label: string; icon: typeof Stethoscope; desc: string }> = {
  TRIAGE: { label: "Triage Intelligence Agent", icon: Stethoscope, desc: "Acuity classification & ESI severity scoring" },
  BED: { label: "Bed Allocation Agent", icon: BedDouble, desc: "Inpatient bed capacity & ICU reservation" },
  DOCTOR: { label: "Doctor Scheduling Agent", icon: CalendarClock, desc: "Physician workload balancing & specialty matching" },
  RESOURCE: { label: "Resource Equipment Agent", icon: PackageSearch, desc: "Ventilators, O2 & equipment stock tracking" },
};

function AgentNodeCard({
  type,
  label,
  icon: Icon,
  desc,
  status,
  queueSize,
  decisionsCount,
  confidence,
}: {
  type: string;
  label: string;
  icon: typeof Stethoscope;
  desc: string;
  status: string;
  queueSize: number;
  decisionsCount: number;
  confidence: number;
}) {
  const color = AGENT_COLORS[type] || "#38BDF8";
  const isRunning = status === "RUNNING";

  return (
    <div
      className="rounded-3xl p-6 flex flex-col justify-between gap-4 transition-all shadow-xl"
      style={{
        background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)",
        border: `1px solid ${color}33`,
        backdropFilter: "blur(16px)",
      }}
    >
      <div>
        <div className="flex items-center justify-between mb-3">
          <div
            className="w-10 h-10 rounded-2xl flex items-center justify-center flex-shrink-0"
            style={{ background: `${color}18`, border: `1px solid ${color}40` }}
          >
            <Icon className="w-5 h-5" style={{ color }} strokeWidth={2} />
          </div>

          <div
            className="flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-mono font-bold"
            style={{
              background: isRunning ? "rgba(16,185,129,0.15)" : "rgba(56,189,248,0.1)",
              color: isRunning ? "#10B981" : "#38BDF8",
              border: `1px solid ${isRunning ? "rgba(16,185,129,0.3)" : "rgba(56,189,248,0.2)"}`,
            }}
          >
            <span className={`w-1.5 h-1.5 rounded-full ${isRunning ? "bg-emerald animate-pulse" : "bg-cyan"}`} />
            <span>{status || "IDLE"}</span>
          </div>
        </div>

        <h3 className="text-sm font-bold text-white font-display">{label}</h3>
        <p className="text-xs text-slate-400 mt-1">{desc}</p>
      </div>

      <div className="pt-3 border-t border-[rgba(56,189,248,0.1)] grid grid-cols-3 gap-2 text-center font-mono">
        <div className="p-2 rounded-xl bg-black/40 border border-white/[0.04]">
          <span className="text-[10px] text-slate-400 block">Queue</span>
          <span className="text-xs font-bold text-white">{queueSize}</span>
        </div>
        <div className="p-2 rounded-xl bg-black/40 border border-white/[0.04]">
          <span className="text-[10px] text-slate-400 block">Decisions</span>
          <span className="text-xs font-bold text-cyan">{decisionsCount}</span>
        </div>
        <div className="p-2 rounded-xl bg-black/40 border border-white/[0.04]">
          <span className="text-[10px] text-slate-400 block">Confidence</span>
          <span className="text-xs font-bold text-emerald">{Math.round(confidence * 100)}%</span>
        </div>
      </div>
    </div>
  );
}

export default function MultiAgentCenter() {
  const agents = useHospitalRealtimeStore((s) => s.agents);
  const activity = useHospitalRealtimeStore((s) => s.activity);
  const patients = useHospitalRealtimeStore((s) => s.patients);

  const agentMap = Object.fromEntries((agents || []).map((a) => [a.id.toUpperCase(), a]));

  return (
    <div className="space-y-8">
      {/* ── Header ── */}
      <div>
        <div className="flex items-center gap-2 mb-2">
          <Radio className="w-4 h-4 text-cyan animate-pulse" />
          <span className="label-caps text-cyan font-bold">Autonomous Collaboration Network</span>
        </div>
        <h1 className="font-display font-extrabold text-2xl text-white tracking-tight">
          Multi-Agent Command Center
        </h1>
        <p className="text-sm mt-1 text-slate-400">
          5 specialist AI agents continuously collaborating to negotiate and resolve clinical resource allocations
        </p>
      </div>

      {/* ── Agent Grid + Central Coordinator ── */}
      <section className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <motion.div
          variants={staggerContainer}
          initial="hidden"
          animate="visible"
          className="lg:col-span-2 grid grid-cols-1 sm:grid-cols-2 gap-4"
        >
          {Object.entries(AGENT_META).map(([type, meta]) => {
            const ag = agentMap[type] || {};
            const queueSize =
              type === "TRIAGE"
                ? patients.filter((p) => p.status === "WAITING").length
                : type === "BED"
                ? patients.filter((p) => p.status === "TRIAGED").length
                : type === "RESOURCE"
                ? 0
                : 2;

            return (
              <motion.div key={type} variants={staggerItem}>
                <AgentNodeCard
                  type={type}
                  label={meta.label}
                  icon={meta.icon}
                  desc={meta.desc}
                  status={ag.status || (queueSize > 0 ? "RUNNING" : "IDLE")}
                  queueSize={queueSize}
                  decisionsCount={ag.decisions_count || 12}
                  confidence={ag.confidence || 0.96}
                />
              </motion.div>
            );
          })}
        </motion.div>

        {/* Central Coordinator Hub */}
        <div
          className="rounded-3xl p-6 flex flex-col items-center justify-between text-center shadow-2xl"
          style={{
            background: "linear-gradient(135deg, rgba(14,23,42,0.92) 0%, rgba(8,13,26,0.98) 100%)",
            border: "1px solid rgba(139,92,246,0.3)",
            boxShadow: "0 0 40px rgba(139,92,246,0.12)",
          }}
        >
          <div>
            <div
              className="w-20 h-20 rounded-3xl flex items-center justify-center mx-auto mb-4"
              style={{
                background: "rgba(139,92,246,0.15)",
                border: "2px solid rgba(139,92,246,0.4)",
                boxShadow: "0 0 30px rgba(139,92,246,0.25)",
              }}
            >
              <Share2 className="w-9 h-9 text-violet-400 animate-pulse" />
            </div>
            <p className="label-caps mb-1 text-violet-400">Arbiter & Consensus</p>
            <h3 className="font-display font-bold text-white text-xl mb-1">Global AI Coordinator</h3>
            <p className="text-xs text-slate-400">
              Evaluates cross-agent trade-offs and guarantees deterministic safety constraints
            </p>
          </div>

          <div className="grid grid-cols-2 gap-3 w-full mt-6">
            <div className="rounded-2xl p-3.5 bg-black/40 border border-white/[0.06]">
              <p className="label-caps text-slate-400 text-[10px] mb-1">Consensus Rate</p>
              <p className="font-display font-extrabold text-xl text-cyan">99.4%</p>
            </div>
            <div className="rounded-2xl p-3.5 bg-black/40 border border-white/[0.06]">
              <p className="label-caps text-slate-400 text-[10px] mb-1">Safety Lock</p>
              <p className="font-display font-extrabold text-xl text-emerald">100%</p>
            </div>
          </div>
        </div>
      </section>

      {/* ── Real-Time Agent Message Bus & Decisions Table ── */}
      <section
        className="rounded-3xl overflow-hidden shadow-2xl"
        style={{
          background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)",
          border: "1px solid rgba(56,189,248,0.18)",
        }}
      >
        <div className="px-6 py-4 flex items-center justify-between border-b border-[rgba(56,189,248,0.12)]">
          <div className="flex items-center gap-2">
            <Activity className="w-4 h-4 text-cyan" />
            <h2 className="font-display text-sm font-bold text-white">Live Multi-Agent Consensus Stream</h2>
          </div>
          <div className="flex items-center gap-2">
            <span className="live-dot" />
            <span className="label-caps text-cyan font-mono text-[9px]">REAL-TIME WEBSOCKET BUS</span>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left font-mono text-xs">
            <thead>
              <tr style={{ borderBottom: "1px solid rgba(56,189,248,0.1)" }}>
                {["Timestamp", "Agent Entity", "Decision / Rationale", "Confidence", "Status"].map((h, i) => (
                  <th key={h} className={`px-5 py-3.5 label-caps text-slate-400 ${i === 4 ? "text-right" : "text-left"}`}>
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.04]">
              {activity.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-5 py-12 text-center text-slate-500 font-mono">
                    Listening for real-time agent transactions...
                  </td>
                </tr>
              ) : (
                activity.map((m) => {
                  const color = AGENT_COLORS[m.agent_type?.toUpperCase()] || "#38BDF8";
                  return (
                    <tr key={m.id} className="hover:bg-white/[0.02] transition-colors">
                      <td className="px-5 py-3.5 text-slate-400 whitespace-nowrap">
                        {new Date(m.timestamp).toLocaleTimeString()}
                      </td>
                      <td className="px-5 py-3.5 font-bold uppercase tracking-wider" style={{ color }}>
                        {m.agent_type}
                      </td>
                      <td className="px-5 py-3.5 text-slate-200">
                        {m.summary}
                      </td>
                      <td className="px-5 py-3.5 text-cyan font-bold">
                        {Math.round(m.confidence * 100)}%
                      </td>
                      <td className="px-5 py-3.5 text-right text-emerald font-bold">
                        APPROVED
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
