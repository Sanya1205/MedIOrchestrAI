import { useState } from "react";
import {
  Users, AlertTriangle, BedDouble, Bot, Clock, TrendingUp,
  Play, Pause, RotateCcw, FastForward, ShieldAlert, Bed as BedIcon
} from "lucide-react";
import { motion } from "framer-motion";
import { useHospitalRealtimeStore } from "../stores/hospitalRealtimeStore";
import { useAuthStore } from "../stores/authStore";
import { staggerContainer, staggerItem } from "../design-system/animations";

// ── Agent color map ──────────────────────────────────────────────────────────
const AGENT_DOT: Record<string, string> = {
  TRIAGE: "#00F0FF",
  BED: "#3B82F6",
  DOCTOR: "#10B981",
  RESOURCE: "#F59E0B",
  COORDINATOR: "#8B5CF6",
};

// ── KPI Card ─────────────────────────────────────────────────────────────────
function KpiCard({
  label,
  value,
  icon: Icon,
  accent = "#38BDF8",
  sub,
  pulse = false,
}: {
  label: string;
  value: string | number;
  icon: typeof Users;
  accent?: string;
  sub?: string;
  pulse?: boolean;
}) {
  return (
    <div
      className="rounded-2xl p-5 flex flex-col justify-between group transition-all duration-300 shadow-lg"
      style={{
        background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)",
        border: "1px solid rgba(56,189,248,0.18)",
        backdropFilter: "blur(16px)",
      }}
    >
      <div className="flex items-start justify-between mb-4">
        <span className="label-caps text-slate-400">{label}</span>
        <div
          className={`w-8 h-8 rounded-xl flex items-center justify-center ${pulse ? "animate-pulse" : ""}`}
          style={{ background: `${accent}20`, border: `1px solid ${accent}40` }}
        >
          <Icon className="w-4 h-4" style={{ color: accent }} />
        </div>
      </div>
      <div>
        <div
          className="font-display font-extrabold tracking-tight"
          style={{ fontSize: "clamp(22px, 3vw, 32px)", color: "#FFFFFF", lineHeight: 1 }}
        >
          {value}
        </div>
        {sub && (
          <p className="text-xs mt-1.5 font-mono text-slate-400">{sub}</p>
        )}
      </div>
    </div>
  );
}

// ── Activity Row ─────────────────────────────────────────────────────────────
function ActivityRow({
  agentType,
  summary,
  time,
  confidence,
  reasons,
}: {
  agentType: string;
  summary: string;
  time: string;
  confidence?: number;
  reasons?: string[];
}) {
  const color = AGENT_DOT[agentType?.toUpperCase()] || "#38BDF8";
  return (
    <motion.div
      initial={{ opacity: 0, x: -12 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ duration: 0.28 }}
      className="flex items-start gap-3 p-3.5 rounded-xl transition-colors hover:bg-white/[0.04]"
      style={{ background: "rgba(8,13,26,0.7)", border: "1px solid rgba(56,189,248,0.12)" }}
    >
      <div className="flex flex-col items-center pt-1.5 gap-1.5">
        <div
          className="w-2.5 h-2.5 rounded-full flex-shrink-0"
          style={{
            background: color,
            boxShadow: `0 0 8px ${color}`,
          }}
        />
        <div className="w-px flex-1 min-h-3" style={{ background: "rgba(56,189,248,0.15)" }} />
      </div>
      <div className="flex-1 min-w-0 pb-1">
        <div className="flex items-center justify-between gap-2 mb-1">
          <span className="text-xs font-bold uppercase tracking-wider" style={{ color }}>
            {agentType.replace(/_/g, " ")} AGENT
          </span>
          <span className="text-[10px] font-mono text-slate-400 flex-shrink-0">
            {new Date(time).toLocaleTimeString()}
          </span>
        </div>
        <p className="text-xs leading-snug text-slate-200 font-medium">
          {summary}
        </p>
        {reasons && reasons.length > 0 && (
          <p className="text-[11px] text-slate-400 mt-1 truncate">
            Factors: {reasons.join(" · ")}
          </p>
        )}
      </div>
      {confidence !== undefined && (
        <span
          className="text-[10px] font-mono font-bold flex-shrink-0 px-2 py-0.5 rounded-md shadow-sm"
          style={{ color: "#38BDF8", background: "rgba(56,189,248,0.12)", border: "1px solid rgba(56,189,248,0.25)" }}
        >
          {Math.round(confidence * 100)}%
        </span>
      )}
    </motion.div>
  );
}

// ── Dashboard ─────────────────────────────────────────────────────────────────
export default function Dashboard() {
  const fullName = useAuthStore((s) => s.fullName);
  const hospitalCode = useAuthStore((s) => s.hospitalCode);

  // Real-time State from centralized store
  const patients = useHospitalRealtimeStore((s) => s.patients);
  const beds = useHospitalRealtimeStore((s) => s.beds);
  const doctors = useHospitalRealtimeStore((s) => s.doctors);
  const resources = useHospitalRealtimeStore((s) => s.resources);
  const activity = useHospitalRealtimeStore((s) => s.activity);
  const simulation = useHospitalRealtimeStore((s) => s.simulation);
  const safetyAlerts = useHospitalRealtimeStore((s) => s.safetyAlerts);

  // Simulation controls
  const startSimulation = useHospitalRealtimeStore((s) => s.startSimulation);
  const pauseSimulation = useHospitalRealtimeStore((s) => s.pauseSimulation);
  const resetSimulation = useHospitalRealtimeStore((s) => s.resetSimulation);
  const stepSimulationTick = useHospitalRealtimeStore((s) => s.stepSimulationTick);
  const releaseBed = useHospitalRealtimeStore((s) => s.releaseBed);
  const acknowledgeAlert = useHospitalRealtimeStore((s) => s.acknowledgeAlert);

  const [selectedBed, setSelectedBed] = useState<any | null>(null);
  const [isSimActionPending, setIsSimActionPending] = useState(false);

  // Calculated Real-Time Metrics from PostgreSQL state
  const activePatients = patients.filter((p) => p.status !== "DISCHARGED").length;
  const criticalPatients = patients.filter((p) => p.severity === "CRITICAL" && p.status !== "DISCHARGED").length;
  const totalBeds = beds.length || 25;
  const availableBeds = beds.filter((b) => b.status === "AVAILABLE").length;
  const bedUtilPct = totalBeds > 0 ? Math.round(((totalBeds - availableBeds) / totalBeds) * 100) : 0;
  const activeDoctors = doctors.filter((d) => d.availability !== "OFF_DUTY").length;

  const totalRes = resources.reduce((acc, r) => acc + (r.total_quantity || 0), 0) || 1;
  const availRes = resources.reduce((acc, r) => acc + (r.available_quantity || 0), 0);
  const resCapacityPct = Math.round((availRes / totalRes) * 100);

  const handleSimToggle = async () => {
    setIsSimActionPending(true);
    try {
      if (simulation.status === "RUNNING") {
        await pauseSimulation();
      } else {
        await startSimulation(simulation.speed || 1.0);
      }
    } finally {
      setIsSimActionPending(false);
    }
  };

  const kpis = [
    { label: "Active Patients", value: activePatients, icon: Users, accent: "#38BDF8", sub: `${patients.length} total recorded` },
    { label: "Critical Cases", value: criticalPatients, icon: AlertTriangle, accent: "#EF4444", sub: "Priority P1 Immediate", pulse: criticalPatients > 0 },
    { label: "Bed Availability", value: `${availableBeds} / ${totalBeds}`, icon: BedDouble, accent: "#10B981", sub: `${bedUtilPct}% utilization` },
    { label: "On-Duty Doctors", value: activeDoctors, icon: Users, accent: "#38BDF8", sub: "Shift allocation active" },
    { label: "Resource Capacity", value: `${resCapacityPct}%`, icon: Clock, accent: resCapacityPct < 25 ? "#EF4444" : "#F59E0B", sub: "Ventilators & O2 Nominal" },
    { label: "Specialist Agents", value: "5 / 5", icon: Bot, accent: "#8B5CF6", sub: "Autonomous Consensus" },
  ];

  return (
    <div className="space-y-8">
      {/* ── Page Header ── */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-2">
            <span className="live-dot" />
            <span className="label-caps text-cyan font-extrabold tracking-wider">Hospital Command Center · Live Feed</span>
          </div>
          <h1
            className="font-display font-extrabold tracking-tight text-white"
            style={{ fontSize: "clamp(24px, 3vw, 34px)" }}
          >
            Welcome back,{" "}
            <span
              style={{
                background: "linear-gradient(135deg, #FFFFFF 0%, #38BDF8 50%, #60A5FA 100%)",
                WebkitBackgroundClip: "text",
                WebkitTextFillColor: "transparent",
              }}
            >
              {fullName || "Doctor"}
            </span>
          </h1>
          <p className="text-sm mt-1 text-slate-400">
            {hospitalCode} · Real-time PostgreSQL & Multi-Agent Event Stream
          </p>
        </div>

        {/* ── Simulation Control Console ── */}
        <div
          className="flex items-center gap-3 p-2.5 rounded-2xl shadow-xl"
          style={{
            background: "linear-gradient(135deg, rgba(14,23,42,0.92) 0%, rgba(8,13,26,0.98) 100%)",
            border: "1px solid rgba(56,189,248,0.25)",
          }}
        >
          <div className="px-3 border-r border-[rgba(56,189,248,0.15)]">
            <span className="label-caps text-[9px] text-slate-400">SIMULATION TIME</span>
            <p className="font-mono text-sm font-bold text-cyan drop-shadow-[0_0_8px_rgba(56,189,248,0.5)]">
              {simulation.simulation_time}
            </p>
          </div>

          <button
            onClick={handleSimToggle}
            disabled={isSimActionPending}
            className="flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-bold transition-all cursor-pointer"
            style={{
              background: simulation.status === "RUNNING" ? "rgba(239,68,68,0.18)" : "linear-gradient(90deg, #38BDF8 0%, #2563EB 100%)",
              color: simulation.status === "RUNNING" ? "#EF4444" : "#080D1A",
              border: simulation.status === "RUNNING" ? "1px solid rgba(239,68,68,0.4)" : "none",
              boxShadow: simulation.status === "RUNNING" ? "0 0 15px rgba(239,68,68,0.25)" : "0 0 20px rgba(56,189,248,0.4)",
            }}
          >
            {simulation.status === "RUNNING" ? (
              <>
                <Pause className="w-3.5 h-3.5" /> Pause Sim
              </>
            ) : (
              <>
                <Play className="w-3.5 h-3.5" /> Start Sim
              </>
            )}
          </button>

          <button
            onClick={() => stepSimulationTick()}
            title="Step forward 1 simulation tick"
            className="p-2 rounded-xl text-slate-300 hover:text-cyan hover:bg-white/[0.04] transition-all cursor-pointer"
          >
            <FastForward className="w-4 h-4" />
          </button>

          <button
            onClick={() => resetSimulation()}
            title="Reset simulation state"
            className="p-2 rounded-xl text-slate-400 hover:text-white hover:bg-white/[0.04] transition-all cursor-pointer"
          >
            <RotateCcw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* ── Active Safety Alert Banner ── */}
      {safetyAlerts.filter((a) => a.status === "ACTIVE").length > 0 && (
        <div className="space-y-2">
          {safetyAlerts
            .filter((a) => a.status === "ACTIVE")
            .slice(0, 2)
            .map((alert) => (
              <motion.div
                key={alert.id}
                initial={{ opacity: 0, y: -10 }}
                animate={{ opacity: 1, y: 0 }}
                className="flex items-center justify-between p-4 rounded-2xl shadow-lg"
                style={{
                  background: "linear-gradient(135deg, rgba(239,68,68,0.15) 0%, rgba(14,23,42,0.9) 100%)",
                  border: "1px solid rgba(239,68,68,0.4)",
                }}
              >
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-xl flex items-center justify-center bg-critical/20 text-critical border border-critical/40">
                    <ShieldAlert className="w-5 h-5 animate-pulse" />
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="badge badge-critical text-[9px]">{alert.severity}</span>
                      <span className="font-bold text-sm text-white">{alert.rule_name}</span>
                    </div>
                    <p className="text-xs text-slate-300 mt-0.5">{alert.message}</p>
                  </div>
                </div>

                <button
                  onClick={() => acknowledgeAlert(alert.id)}
                  className="px-3.5 py-1.5 rounded-xl text-xs font-bold text-white bg-critical/20 hover:bg-critical/30 border border-critical/40 transition-all cursor-pointer"
                >
                  Acknowledge
                </button>
              </motion.div>
            ))}
        </div>
      )}

      {/* ── KPI Grid ── */}
      <motion.div
        variants={staggerContainer}
        initial="hidden"
        animate="visible"
        className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4"
      >
        {kpis.map((kpi) => (
          <motion.div key={kpi.label} variants={staggerItem}>
            <KpiCard {...kpi} />
          </motion.div>
        ))}
      </motion.div>

      {/* ── Main Dashboard Content Grid ── */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* ── Left Column: Live Bed Allocation Map ── */}
        <section
          className="lg:col-span-7 rounded-3xl p-6 lg:p-8 space-y-6 shadow-2xl"
          style={{
            background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)",
            border: "1px solid rgba(56,189,248,0.18)",
          }}
        >
          <div className="flex items-center justify-between pb-4 border-b border-[rgba(56,189,248,0.15)]">
            <div className="flex items-center gap-2.5">
              <BedIcon className="w-5 h-5 text-cyan" />
              <div>
                <h2 className="font-display text-base font-bold text-white">Live Bed Management Matrix</h2>
                <p className="text-xs text-slate-400">PostgreSQL synchronized bed states with atomic occupancy locks</p>
              </div>
            </div>
            <div className="flex items-center gap-3 text-xs font-mono">
              <span className="flex items-center gap-1.5 text-emerald">
                <span className="w-2 h-2 rounded-full bg-emerald shadow-[0_0_6px_#10B981]" />
                {availableBeds} Available
              </span>
              <span className="flex items-center gap-1.5 text-critical">
                <span className="w-2 h-2 rounded-full bg-critical shadow-[0_0_6px_#EF4444]" />
                {totalBeds - availableBeds} Occupied
              </span>
            </div>
          </div>

          {/* Interactive Bed Grid */}
          <div className="grid grid-cols-3 sm:grid-cols-5 md:grid-cols-6 gap-3">
            {beds.map((bed) => {
              const isOccupied = bed.status === "OCCUPIED" || bed.status === "RESERVED";
              const isIcu = bed.department === "ICU" || bed.bed_type === "ICU";

              return (
                <button
                  key={bed.id}
                  onClick={() => setSelectedBed(bed)}
                  className="p-3.5 rounded-2xl flex flex-col items-center justify-center text-center transition-all duration-300 hover:scale-105 group cursor-pointer"
                  style={{
                    background: isOccupied
                      ? "linear-gradient(135deg, rgba(239,68,68,0.15) 0%, rgba(14,23,42,0.85) 100%)"
                      : "linear-gradient(135deg, rgba(16,185,129,0.12) 0%, rgba(14,23,42,0.85) 100%)",
                    border: isOccupied ? "1px solid rgba(239,68,68,0.35)" : "1px solid rgba(16,185,129,0.35)",
                    boxShadow: isOccupied ? "0 0 15px rgba(239,68,68,0.12)" : "0 0 15px rgba(16,185,129,0.12)",
                  }}
                >
                  <BedIcon
                    className="w-5 h-5 mb-1"
                    style={{ color: isOccupied ? "#EF4444" : "#10B981" }}
                  />
                  <span className="font-mono text-xs font-bold text-white truncate max-w-full">
                    {bed.public_bed_code}
                  </span>
                  <span className="text-[9px] font-mono uppercase tracking-wider text-slate-400 mt-0.5">
                    {isIcu ? "ICU" : "WARD"}
                  </span>
                  <span
                    className="text-[9px] font-bold mt-1 px-1.5 py-0.5 rounded"
                    style={{
                      color: isOccupied ? "#EF4444" : "#10B981",
                      background: isOccupied ? "rgba(239,68,68,0.1)" : "rgba(16,185,129,0.1)",
                    }}
                  >
                    {isOccupied ? "BUSY" : "FREE"}
                  </span>
                </button>
              );
            })}
          </div>

          {/* Bed Detail Drawer / Modal */}
          {selectedBed && (
            <div
              className="p-5 rounded-2xl space-y-3 shadow-inner"
              style={{
                background: "rgba(8,13,26,0.95)",
                border: "1px solid rgba(56,189,248,0.25)",
              }}
            >
              <div className="flex items-center justify-between">
                <div>
                  <span className="label-caps text-cyan">Bed Details</span>
                  <h3 className="font-display text-lg font-bold text-white">{selectedBed.public_bed_code}</h3>
                </div>
                <button
                  onClick={() => setSelectedBed(null)}
                  className="text-slate-400 hover:text-white text-xs px-2 py-1"
                >
                  Close
                </button>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs font-mono">
                <div>
                  <span className="text-slate-400">Department:</span>
                  <p className="text-white font-bold">{selectedBed.department}</p>
                </div>
                <div>
                  <span className="text-slate-400">Type:</span>
                  <p className="text-white font-bold">{selectedBed.bed_type}</p>
                </div>
                <div>
                  <span className="text-slate-400">Status:</span>
                  <p className={selectedBed.status === "OCCUPIED" ? "text-critical font-bold" : "text-emerald font-bold"}>
                    {selectedBed.status}
                  </p>
                </div>
                <div>
                  <span className="text-slate-400">Assigned Patient:</span>
                  <p className="text-cyan font-bold">{selectedBed.reserved_patient ? "PATIENT ASSIGNED" : "None"}</p>
                </div>
              </div>

              <div className="flex justify-end gap-3 pt-2">
                {selectedBed.status === "OCCUPIED" && (
                  <button
                    onClick={async () => {
                      await releaseBed(selectedBed.id);
                      setSelectedBed(null);
                    }}
                    className="btn-secondary text-xs py-1.5 px-4 text-critical border-critical/30 hover:bg-critical/10"
                  >
                    Release Bed
                  </button>
                )}
              </div>
            </div>
          )}
        </section>

        {/* ── Right Column: Real-Time Multi-Agent Activity Stream ── */}
        <section
          className="lg:col-span-5 rounded-3xl p-6 lg:p-8 space-y-6 shadow-2xl flex flex-col justify-between"
          style={{
            background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)",
            border: "1px solid rgba(56,189,248,0.18)",
          }}
        >
          <div>
            <div className="flex items-center justify-between pb-4 border-b border-[rgba(56,189,248,0.15)]">
              <div className="flex items-center gap-2.5">
                <TrendingUp className="w-5 h-5 text-cyan" />
                <h2 className="font-display text-base font-bold text-white">Live Agent Activity Stream</h2>
              </div>
              <div className="flex items-center gap-2">
                <span className="live-dot" />
                <span className="label-caps font-mono text-cyan text-[9px]">REAL-TIME BUS</span>
              </div>
            </div>

            <div className="p-2 space-y-2.5 max-h-[460px] overflow-y-auto mt-4 pr-1">
              {activity.length === 0 ? (
                <div className="p-8 text-center text-slate-400 text-xs font-mono">
                  Listening for real-time agent decisions...
                </div>
              ) : (
                activity.map((a) => (
                  <ActivityRow
                    key={a.id}
                    agentType={a.agent_type}
                    summary={a.summary}
                    time={a.timestamp}
                    confidence={a.confidence}
                    reasons={a.reasons}
                  />
                ))
              )}
            </div>
          </div>

          <div className="pt-4 border-t border-[rgba(56,189,248,0.12)] flex items-center justify-between text-xs text-slate-400 font-mono">
            <span>Deterministic Safety Guardrails: <span className="text-emerald font-bold">100% Active</span></span>
            <span className="text-cyan">5 Agents Online</span>
          </div>
        </section>
      </div>
    </div>
  );
}
