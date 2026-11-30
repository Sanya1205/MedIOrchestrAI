import { useState } from "react";
import {
  Plus, X, Users, Bed as BedIcon, Play, Pause,
  Heart, Activity, Sparkles, AlertCircle, Zap
} from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { useHospitalRealtimeStore } from "../stores/hospitalRealtimeStore";
import type { Patient } from "../api/services";

const EMPTY_FORM = {
  age: 45,
  gender: "M",
  department: "EMERGENCY",
  heart_rate: 80,
  spo2: 98,
  systolic_bp: 120,
  diastolic_bp: 80,
  temperature: 37.0,
  emergency_status: false,
  symptoms: "chest pain, shortness of breath",
};

const PRIORITY_STYLES: Record<string, { color: string; bg: string; border: string }> = {
  P1: { color: "#EF4444", bg: "rgba(239,68,68,0.15)", border: "rgba(239,68,68,0.4)" },
  P2: { color: "#F59E0B", bg: "rgba(245,158,11,0.15)", border: "rgba(245,158,11,0.4)" },
  P3: { color: "#38BDF8", bg: "rgba(56,189,248,0.15)", border: "rgba(56,189,248,0.4)" },
  P4: { color: "#8B96A5", bg: "rgba(139,150,165,0.12)", border: "rgba(139,150,165,0.25)" },
};

export default function Patients() {
  const patients = useHospitalRealtimeStore((s) => s.patients);
  const beds = useHospitalRealtimeStore((s) => s.beds);
  const simulation = useHospitalRealtimeStore((s) => s.simulation);
  const addPatient = useHospitalRealtimeStore((s) => s.addPatient);
  const runTriage = useHospitalRealtimeStore((s) => s.runTriage);
  const assignBed = useHospitalRealtimeStore((s) => s.assignBed);
  const toggleSimulationStream = useHospitalRealtimeStore((s) => s.toggleSimulationStream);
  const stepSimulationTick = useHospitalRealtimeStore((s) => s.stepSimulationTick);

  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [selectedPatient, setSelectedPatient] = useState<Patient | null>(null);
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [triagingPatientId, setTriagingPatientId] = useState<string | null>(null);
  const [assigningBedPatientId, setAssigningBedPatientId] = useState<string | null>(null);
  const [selectedBedId, setSelectedBedId] = useState<string>("");
  const [isStepping, setIsStepping] = useState(false);

  const isStreaming = simulation.status === "RUNNING";

  const filteredPatients = patients.filter((p) => {
    if (!statusFilter) return true;
    return p.status === statusFilter;
  });

  const availableBeds = beds.filter((b) => b.status === "AVAILABLE");

  // Metrics
  const criticalCount = patients.filter((p) => p.priority === "P1" || p.severity === "CRITICAL").length;
  const waitingCount = patients.filter((p) => p.status === "WAITING").length;
  const admittedCount = patients.filter((p) => p.status === "ADMITTED").length;

  const handleCreatePatient = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);
    try {
      const symList = form.symptoms.split(",").map((s) => s.trim()).filter(Boolean);
      await addPatient({
        age: Number(form.age),
        gender: form.gender,
        department: form.department,
        heart_rate: Number(form.heart_rate),
        spo2: Number(form.spo2),
        systolic_bp: Number(form.systolic_bp),
        diastolic_bp: Number(form.diastolic_bp),
        temperature: Number(form.temperature),
        emergency_status: form.emergency_status,
        symptoms: symList,
        status: "WAITING",
      });
      setShowForm(false);
      setForm(EMPTY_FORM);
    } catch (err: any) {
      alert(`Error creating patient: ${err?.message || "Internal error"}`);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleRunTriage = async (patientId: string) => {
    setTriagingPatientId(patientId);
    try {
      await runTriage(patientId);
    } catch (err: any) {
      alert(`Triage failed: ${err?.message || "Internal error"}`);
    } finally {
      setTriagingPatientId(null);
    }
  };

  const handleAssignBed = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!assigningBedPatientId || !selectedBedId) return;

    try {
      await assignBed(selectedBedId, assigningBedPatientId);
      setAssigningBedPatientId(null);
      setSelectedBedId("");
    } catch (err: any) {
      alert(`Bed allocation failed: ${err?.response?.data?.detail || err?.message || "Conflict error"}`);
    }
  };

  const handleStepTick = async () => {
    setIsStepping(true);
    try {
      await stepSimulationTick();
    } finally {
      setIsStepping(false);
    }
  };

  const handleAutoAdmitRandom = async () => {
    const isEmerg = Math.random() < 0.4;
    const depts = ["EMERGENCY", "ICU", "GENERAL_WARD", "SURGERY"];
    const complaints = [
      ["acute chest pain", "dyspnea"],
      ["severe abdominal cramps", "tachycardia"],
      ["syncope", "hypotension"],
      ["high fever", "chills", "cough"],
      ["closed fracture", "pain"],
    ];

    await addPatient({
      age: Math.floor(Math.random() * 65) + 20,
      gender: Math.random() < 0.5 ? "M" : "F",
      department: isEmerg ? "ICU" : depts[Math.floor(Math.random() * depts.length)],
      heart_rate: isEmerg ? Math.floor(Math.random() * 30) + 120 : Math.floor(Math.random() * 25) + 70,
      spo2: isEmerg ? Math.floor(Math.random() * 8) + 85 : Math.floor(Math.random() * 5) + 95,
      systolic_bp: Math.floor(Math.random() * 60) + 100,
      diastolic_bp: Math.floor(Math.random() * 30) + 65,
      temperature: 37.2,
      emergency_status: isEmerg,
      symptoms: complaints[Math.floor(Math.random() * complaints.length)],
      status: "WAITING",
    });
  };

  return (
    <div className="space-y-8">
      {/* ── Header ── */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-2">
            <span className="live-dot" />
            <span className="label-caps text-cyan font-bold">PostgreSQL Real-Time Intake Queue</span>
          </div>
          <h1 className="font-display font-extrabold text-2xl text-white tracking-tight">
            Patient Intake & Clinical Acuity
          </h1>
          <p className="text-sm mt-1 text-slate-400">
            Real-time patient intake stream with autonomous multi-agent triage assessment
          </p>
        </div>

        <div className="flex items-center gap-3">
          <select
            className="field !w-auto text-xs py-2 px-3 bg-slate-900 border-slate-700 text-white rounded-xl font-mono"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            <option value="">All Statuses ({patients.length})</option>
            <option value="WAITING">Waiting ({waitingCount})</option>
            <option value="TRIAGED">Triaged ({patients.filter((p) => p.status === "TRIAGED").length})</option>
            <option value="ADMITTED">Admitted ({admittedCount})</option>
            <option value="DISCHARGED">Discharged</option>
          </select>

          <button
            onClick={() => setShowForm(true)}
            className="btn-primary flex items-center gap-2 cursor-pointer shadow-lg shadow-cyan-500/20 text-xs"
          >
            <Plus className="w-4 h-4" />
            <span>New Patient</span>
          </button>
        </div>
      </div>

      {/* ── Real-Time Live Telemetry & Simulation Controller Banner ── */}
      <div
        className="rounded-3xl p-5 shadow-2xl flex flex-col lg:flex-row items-start lg:items-center justify-between gap-5"
        style={{
          background: isStreaming
            ? "linear-gradient(135deg, rgba(16,185,129,0.1) 0%, rgba(8,13,26,0.95) 100%)"
            : "linear-gradient(135deg, rgba(14,23,42,0.9) 0%, rgba(8,13,26,0.95) 100%)",
          border: isStreaming ? "1px solid rgba(16,185,129,0.4)" : "1px solid rgba(56,189,248,0.2)",
        }}
      >
        <div className="flex items-center gap-4">
          <div
            className="w-12 h-12 rounded-2xl flex items-center justify-center relative shadow-lg"
            style={{
              background: isStreaming ? "rgba(16,185,129,0.2)" : "rgba(56,189,248,0.15)",
              border: isStreaming ? "1px solid rgba(16,185,129,0.4)" : "1px solid rgba(56,189,248,0.3)",
            }}
          >
            <Activity className={`w-6 h-6 ${isStreaming ? "text-emerald animate-pulse" : "text-cyan"}`} />
            {isStreaming && (
              <span className="absolute -top-1 -right-1 w-3 h-3 rounded-full bg-emerald animate-ping" />
            )}
          </div>

          <div>
            <div className="flex items-center gap-2">
              <span className={`w-2 h-2 rounded-full ${isStreaming ? "bg-emerald shadow-[0_0_8px_#10B981]" : "bg-amber-400"}`} />
              <span className="label-caps text-xs font-mono font-bold" style={{ color: isStreaming ? "#10B981" : "#F59E0B" }}>
                {isStreaming ? "LIVE AUTONOMOUS STREAMING" : "STREAM PAUSED"}
              </span>
              <span className="text-slate-500 font-mono text-xs">·</span>
              <span className="text-xs font-mono text-white font-bold">Sim Time: {simulation.simulation_time}</span>
              <span className="text-xs font-mono text-slate-400">(Tick #{simulation.ticks})</span>
            </div>
            <p className="text-xs text-slate-400 mt-0.5">
              Live vitals telemetry, autonomous AI triage, and real-time bed orchestration
            </p>
          </div>
        </div>

        {/* Action Controls */}
        <div className="flex flex-wrap items-center gap-2.5 w-full lg:w-auto">
          <button
            onClick={toggleSimulationStream}
            className="flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-bold transition-all cursor-pointer shadow-md"
            style={{
              background: isStreaming ? "rgba(239,68,68,0.15)" : "rgba(16,185,129,0.18)",
              border: isStreaming ? "1px solid rgba(239,68,68,0.4)" : "1px solid rgba(16,185,129,0.4)",
              color: isStreaming ? "#EF4444" : "#10B981",
            }}
          >
            {isStreaming ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
            <span>{isStreaming ? "Pause Live Stream" : "Start Live Stream"}</span>
          </button>

          <button
            onClick={handleStepTick}
            disabled={isStepping}
            className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-bold text-cyan bg-cyan/10 hover:bg-cyan/20 border border-cyan/30 transition-all cursor-pointer"
          >
            <Zap className="w-3.5 h-3.5" />
            <span>Step Tick</span>
          </button>

          <button
            onClick={handleAutoAdmitRandom}
            className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-bold text-slate-200 bg-white/[0.05] hover:bg-white/[0.1] border border-white/[0.1] transition-all cursor-pointer"
          >
            <Sparkles className="w-3.5 h-3.5 text-cyan" />
            <span>+ Simulate Arrival</span>
          </button>
        </div>
      </div>

      {/* ── Patient KPI Quick Counters ── */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div className="p-4 rounded-2xl bg-slate-900/60 border border-[rgba(56,189,248,0.15)] flex items-center justify-between">
          <div>
            <span className="label-caps text-slate-400 text-[10px]">Active Queue</span>
            <p className="text-xl font-bold font-mono text-white mt-0.5">{patients.length}</p>
          </div>
          <Users className="w-5 h-5 text-cyan" />
        </div>

        <div className="p-4 rounded-2xl bg-slate-900/60 border border-critical/25 flex items-center justify-between">
          <div>
            <span className="label-caps text-slate-400 text-[10px]">Critical Acuity (P1)</span>
            <p className="text-xl font-bold font-mono text-critical mt-0.5">{criticalCount}</p>
          </div>
          <AlertCircle className="w-5 h-5 text-critical" />
        </div>

        <div className="p-4 rounded-2xl bg-slate-900/60 border border-amber-500/25 flex items-center justify-between">
          <div>
            <span className="label-caps text-slate-400 text-[10px]">Waiting AI Triage</span>
            <p className="text-xl font-bold font-mono text-amber-400 mt-0.5">{waitingCount}</p>
          </div>
          <Activity className="w-5 h-5 text-amber-400" />
        </div>

        <div className="p-4 rounded-2xl bg-slate-900/60 border border-emerald/25 flex items-center justify-between">
          <div>
            <span className="label-caps text-slate-400 text-[10px]">Admitted to Beds</span>
            <p className="text-xl font-bold font-mono text-emerald mt-0.5">{admittedCount}</p>
          </div>
          <BedIcon className="w-5 h-5 text-emerald" />
        </div>
      </div>

      {/* ── Patient Table ── */}
      <div
        className="rounded-3xl overflow-hidden shadow-2xl"
        style={{
          background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)",
          border: "1px solid rgba(56,189,248,0.18)",
        }}
      >
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr style={{ borderBottom: "1px solid rgba(56,189,248,0.12)" }}>
                {["Patient Code", "Demographics", "Live Vitals Telemetry", "Acuity / Priority", "Department", "Status", "Actions"].map(
                  (h, i) => (
                    <th
                      key={h}
                      className={`px-5 py-4 label-caps text-slate-400 ${i === 6 ? "text-right" : "text-left"}`}
                    >
                      {h}
                    </th>
                  )
                )}
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.04]">
              {filteredPatients.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-5 py-14 text-center">
                    <Users className="w-8 h-8 mx-auto mb-3 text-slate-500" />
                    <p className="text-sm text-slate-400">
                      No patients found matching this filter. Click "+ New Patient" or "+ Simulate Arrival" to admit one.
                    </p>
                  </td>
                </tr>
              ) : (
                filteredPatients.map((p) => {
                  const priorityStyle = p.priority ? PRIORITY_STYLES[p.priority] || PRIORITY_STYLES.P3 : null;

                  return (
                    <tr
                      key={p.id}
                      onClick={() => setSelectedPatient(p)}
                      className="hover:bg-white/[0.03] cursor-pointer transition-colors"
                    >
                      <td className="px-5 py-4 font-mono font-bold text-xs text-cyan">
                        <div className="flex items-center gap-2">
                          <span
                            className={`w-1.5 h-1.5 rounded-full ${
                              p.status === "ADMITTED"
                                ? "bg-emerald animate-pulse"
                                : p.status === "WAITING"
                                ? "bg-amber-400 animate-ping"
                                : "bg-cyan"
                            }`}
                          />
                          {p.public_patient_code}
                        </div>
                      </td>

                      <td className="px-5 py-4 text-xs font-medium text-slate-200">
                        {p.gender === "M" ? "Male" : "Female"}, {p.age || "—"} yrs
                      </td>

                      {/* Live Vitals Telemetry */}
                      <td className="px-5 py-4 text-xs font-mono">
                        <div className="flex items-center gap-2.5">
                          <span
                            className={`px-2 py-0.5 rounded-md font-bold text-[11px] ${
                              p.spo2 && p.spo2 < 92
                                ? "bg-critical/20 text-critical border border-critical/40 animate-pulse"
                                : "bg-emerald/10 text-emerald border border-emerald/20"
                            }`}
                          >
                            SpO2: {p.spo2 || "—"}%
                          </span>
                          <span className="text-slate-600">·</span>
                          <span
                            className={`flex items-center gap-1 font-bold ${
                              p.heart_rate && p.heart_rate > 120
                                ? "text-critical animate-pulse"
                                : "text-slate-300"
                            }`}
                          >
                            <Heart className={`w-3 h-3 ${p.status === "ADMITTED" ? "text-critical animate-ping" : "text-slate-500"}`} />
                            HR: {p.heart_rate || "—"}
                          </span>
                        </div>
                      </td>

                      <td className="px-5 py-4">
                        {priorityStyle ? (
                          <span
                            className="px-2.5 py-1 rounded-lg text-[10px] font-mono font-bold uppercase tracking-wider shadow-sm"
                            style={{
                              color: priorityStyle.color,
                              background: priorityStyle.bg,
                              border: `1px solid ${priorityStyle.border}`,
                            }}
                          >
                            {p.priority} · {p.severity}
                          </span>
                        ) : (
                          <span className="text-xs text-slate-500 font-mono">Unassessed</span>
                        )}
                      </td>

                      <td className="px-5 py-4 text-xs text-slate-300 font-mono">
                        {p.department?.replace(/_/g, " ")}
                      </td>

                      <td className="px-5 py-4">
                        <span className="inline-flex items-center gap-1.5 text-xs font-medium text-white">
                          <span
                            className="w-2 h-2 rounded-full"
                            style={{
                              background:
                                p.status === "ADMITTED"
                                  ? "#10B981"
                                  : p.status === "TRIAGED"
                                  ? "#38BDF8"
                                  : "#F59E0B",
                              boxShadow: `0 0 6px ${
                                p.status === "ADMITTED"
                                  ? "#10B981"
                                  : p.status === "TRIAGED"
                                  ? "#38BDF8"
                                  : "#F59E0B"
                              }`,
                            }}
                          />
                          {p.status}
                        </span>
                      </td>

                      <td className="px-5 py-4 text-right">
                        <div className="flex items-center justify-end gap-2" onClick={(e) => e.stopPropagation()}>
                          {p.status === "WAITING" && (
                            <button
                              onClick={() => handleRunTriage(p.id)}
                              disabled={triagingPatientId === p.id}
                              className="px-3 py-1.5 rounded-xl text-xs font-bold text-cyan bg-cyan/10 hover:bg-cyan/20 border border-cyan/30 transition-all cursor-pointer shadow-sm"
                            >
                              {triagingPatientId === p.id ? "Triaging..." : "Run AI Triage"}
                            </button>
                          )}

                          {p.status === "TRIAGED" && !p.assigned_bed && (
                            <button
                              onClick={() => setAssigningBedPatientId(p.id)}
                              className="px-3 py-1.5 rounded-xl text-xs font-bold text-emerald bg-emerald/10 hover:bg-emerald/20 border border-emerald/30 transition-all cursor-pointer flex items-center gap-1 shadow-sm"
                            >
                              <BedIcon className="w-3.5 h-3.5" /> Assign Bed
                            </button>
                          )}

                          <button
                            onClick={() => setSelectedPatient(p)}
                            className="px-2.5 py-1.5 rounded-xl text-xs text-slate-400 hover:text-white hover:bg-white/[0.05] transition-all cursor-pointer"
                          >
                            Details
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* ── Assign Bed Modal ── */}
      <AnimatePresence>
        {assigningBedPatientId && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="absolute inset-0 bg-black/80 backdrop-blur-md"
              onClick={() => setAssigningBedPatientId(null)}
            />
            <motion.div
              initial={{ opacity: 0, scale: 0.95, y: 16 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95, y: 16 }}
              className="relative w-full max-w-lg rounded-3xl p-6 shadow-2xl z-10 space-y-5"
              style={{
                background: "linear-gradient(135deg, rgba(14,23,42,0.98) 0%, rgba(8,13,26,0.99) 100%)",
                border: "1px solid rgba(56,189,248,0.25)",
              }}
            >
              <div className="flex items-center justify-between pb-3 border-b border-[rgba(56,189,248,0.15)]">
                <div className="flex items-center gap-2.5">
                  <BedIcon className="w-5 h-5 text-emerald" />
                  <h3 className="font-display font-bold text-lg text-white">Select Available Bed</h3>
                </div>
                <button
                  onClick={() => setAssigningBedPatientId(null)}
                  className="text-slate-400 hover:text-white p-1"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              {availableBeds.length === 0 ? (
                <div className="p-6 text-center text-critical text-sm font-mono">
                  No beds currently available. Please release a bed from the Command Center.
                </div>
              ) : (
                <form onSubmit={handleAssignBed} className="space-y-4">
                  <div>
                    <label className="label-caps text-slate-400 mb-2 block">Choose Bed from Real-Time Pool</label>
                    <select
                      required
                      className="field w-full bg-slate-900 border-slate-700 text-white rounded-xl p-3 text-sm"
                      value={selectedBedId}
                      onChange={(e) => setSelectedBedId(e.target.value)}
                    >
                      <option value="">Select a bed...</option>
                      {availableBeds.map((b) => (
                        <option key={b.id} value={b.id}>
                          {b.public_bed_code} ({b.department} - {b.bed_type})
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="flex justify-end gap-3 pt-3">
                    <button
                      type="button"
                      onClick={() => setAssigningBedPatientId(null)}
                      className="btn-secondary text-xs"
                    >
                      Cancel
                    </button>
                    <button
                      type="submit"
                      disabled={!selectedBedId}
                      className="btn-primary text-xs"
                    >
                      Confirm Allocation
                    </button>
                  </div>
                </form>
              )}
            </motion.div>
          </div>
        )}
      </AnimatePresence>

      {/* ── New Patient Modal ── */}
      <AnimatePresence>
        {showForm && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="absolute inset-0 bg-black/80 backdrop-blur-md"
              onClick={() => setShowForm(false)}
            />
            <motion.div
              initial={{ opacity: 0, scale: 0.95, y: 16 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95, y: 16 }}
              className="relative w-full max-w-2xl max-h-[90vh] overflow-y-auto rounded-3xl p-6 lg:p-8 shadow-2xl z-10"
              style={{
                background: "linear-gradient(135deg, rgba(14,23,42,0.98) 0%, rgba(8,13,26,0.99) 100%)",
                border: "1px solid rgba(56,189,248,0.25)",
              }}
            >
              <div className="flex items-center justify-between pb-4 border-b border-[rgba(56,189,248,0.15)] mb-6">
                <div>
                  <span className="label-caps text-cyan">New Patient Intake</span>
                  <h3 className="font-display font-bold text-xl text-white">Record Patient Clinical State</h3>
                </div>
                <button
                  onClick={() => setShowForm(false)}
                  className="text-slate-400 hover:text-white p-1 rounded-lg"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              <form onSubmit={handleCreatePatient} className="space-y-6">
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <div>
                    <label className="label-caps text-slate-400 mb-1.5 block">Age</label>
                    <input
                      type="number"
                      required
                      min={0}
                      max={120}
                      className="field w-full bg-slate-900 border-slate-700 text-white rounded-xl p-2.5 text-sm"
                      value={form.age}
                      onChange={(e) => setForm({ ...form, age: Number(e.target.value) })}
                    />
                  </div>
                  <div>
                    <label className="label-caps text-slate-400 mb-1.5 block">Gender</label>
                    <select
                      className="field w-full bg-slate-900 border-slate-700 text-white rounded-xl p-2.5 text-sm"
                      value={form.gender}
                      onChange={(e) => setForm({ ...form, gender: e.target.value })}
                    >
                      <option value="M">Male</option>
                      <option value="F">Female</option>
                      <option value="OTHER">Other</option>
                    </select>
                  </div>
                  <div>
                    <label className="label-caps text-slate-400 mb-1.5 block">Department</label>
                    <select
                      className="field w-full bg-slate-900 border-slate-700 text-white rounded-xl p-2.5 text-sm"
                      value={form.department}
                      onChange={(e) => setForm({ ...form, department: e.target.value })}
                    >
                      <option value="EMERGENCY">Emergency</option>
                      <option value="ICU">ICU</option>
                      <option value="GENERAL_WARD">General Ward</option>
                      <option value="SURGERY">Surgery</option>
                    </select>
                  </div>
                </div>

                <div>
                  <h4 className="label-caps text-cyan mb-3">Triage Vital Signs</h4>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                    <div>
                      <label className="text-xs text-slate-400 mb-1 block">Heart Rate (BPM)</label>
                      <input
                        type="number"
                        className="field w-full bg-slate-900 border-slate-700 text-white rounded-xl p-2.5 text-sm font-mono"
                        value={form.heart_rate}
                        onChange={(e) => setForm({ ...form, heart_rate: Number(e.target.value) })}
                      />
                    </div>
                    <div>
                      <label className="text-xs text-slate-400 mb-1 block">SpO2 (%)</label>
                      <input
                        type="number"
                        className="field w-full bg-slate-900 border-slate-700 text-white rounded-xl p-2.5 text-sm font-mono"
                        value={form.spo2}
                        onChange={(e) => setForm({ ...form, spo2: Number(e.target.value) })}
                      />
                    </div>
                    <div>
                      <label className="text-xs text-slate-400 mb-1 block">Systolic BP</label>
                      <input
                        type="number"
                        className="field w-full bg-slate-900 border-slate-700 text-white rounded-xl p-2.5 text-sm font-mono"
                        value={form.systolic_bp}
                        onChange={(e) => setForm({ ...form, systolic_bp: Number(e.target.value) })}
                      />
                    </div>
                    <div>
                      <label className="text-xs text-slate-400 mb-1 block">Diastolic BP</label>
                      <input
                        type="number"
                        className="field w-full bg-slate-900 border-slate-700 text-white rounded-xl p-2.5 text-sm font-mono"
                        value={form.diastolic_bp}
                        onChange={(e) => setForm({ ...form, diastolic_bp: Number(e.target.value) })}
                      />
                    </div>
                  </div>
                </div>

                <div>
                  <label className="label-caps text-slate-400 mb-1.5 block">Presenting Symptoms</label>
                  <input
                    type="text"
                    placeholder="e.g. chest pain, shortness of breath, dizziness"
                    className="field w-full bg-slate-900 border-slate-700 text-white rounded-xl p-2.5 text-sm"
                    value={form.symptoms}
                    onChange={(e) => setForm({ ...form, symptoms: e.target.value })}
                  />
                </div>

                <div className="flex items-center gap-3 p-3.5 rounded-xl bg-critical/10 border border-critical/30">
                  <input
                    type="checkbox"
                    id="emergency_status"
                    className="w-4 h-4 rounded text-critical focus:ring-critical cursor-pointer"
                    checked={form.emergency_status}
                    onChange={(e) => setForm({ ...form, emergency_status: e.target.checked })}
                  />
                  <label htmlFor="emergency_status" className="text-xs font-bold text-slate-200 cursor-pointer">
                    Flag as Critical / Emergency Status (Priority P1 Override)
                  </label>
                </div>

                <div className="flex items-center justify-end gap-3 pt-4 border-t border-[rgba(56,189,248,0.15)]">
                  <button
                    type="button"
                    onClick={() => setShowForm(false)}
                    className="btn-secondary text-xs"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={isSubmitting}
                    className="btn-primary text-xs"
                  >
                    {isSubmitting ? "Submitting..." : "Admit to PostgreSQL Queue"}
                  </button>
                </div>
              </form>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

      {/* ── Patient Details Drawer ── */}
      <AnimatePresence>
        {selectedPatient && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="absolute inset-0 bg-black/80 backdrop-blur-md"
              onClick={() => setSelectedPatient(null)}
            />
            <motion.div
              initial={{ opacity: 0, scale: 0.95, y: 16 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95, y: 16 }}
              className="relative w-full max-w-xl rounded-3xl p-6 lg:p-8 shadow-2xl z-10 space-y-6"
              style={{
                background: "linear-gradient(135deg, rgba(14,23,42,0.98) 0%, rgba(8,13,26,0.99) 100%)",
                border: "1px solid rgba(56,189,248,0.25)",
              }}
            >
              <div className="flex items-center justify-between pb-4 border-b border-[rgba(56,189,248,0.15)]">
                <div>
                  <span className="label-caps text-cyan">Clinical Overview</span>
                  <h3 className="font-display font-bold text-xl text-white">
                    Patient {selectedPatient.public_patient_code}
                  </h3>
                </div>
                <button
                  onClick={() => setSelectedPatient(null)}
                  className="text-slate-400 hover:text-white p-1 rounded-lg"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 p-4 rounded-2xl bg-black/40 border border-white/[0.06] text-xs font-mono">
                <div>
                  <span className="text-slate-400">Acuity Level</span>
                  <p className="text-white font-bold">{selectedPatient.priority || "Unassigned"}</p>
                </div>
                <div>
                  <span className="text-slate-400">Severity</span>
                  <p className="text-cyan font-bold">{selectedPatient.severity || "MODERATE"}</p>
                </div>
                <div>
                  <span className="text-slate-400">Heart Rate</span>
                  <p className="text-white font-bold">{selectedPatient.heart_rate || "—"} bpm</p>
                </div>
                <div>
                  <span className="text-slate-400">SpO2 Level</span>
                  <p className="text-emerald font-bold">{selectedPatient.spo2 || "—"}%</p>
                </div>
              </div>

              <div>
                <span className="label-caps text-slate-400 mb-1.5 block">Recorded Symptoms</span>
                <div className="flex flex-wrap gap-2">
                  {(selectedPatient.symptoms || ["General observation"]).map((s, i) => (
                    <span key={i} className="px-2.5 py-1 rounded-lg bg-white/[0.06] text-xs text-slate-200 border border-white/[0.08]">
                      {s}
                    </span>
                  ))}
                </div>
              </div>

              <div className="flex justify-end gap-3 pt-4 border-t border-[rgba(56,189,248,0.15)]">
                <button
                  onClick={() => setSelectedPatient(null)}
                  className="btn-secondary text-xs"
                >
                  Close
                </button>
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </div>
  );
}
