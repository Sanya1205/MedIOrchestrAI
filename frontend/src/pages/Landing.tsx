import { useState, useEffect, useRef } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  ShieldCheck,
  Activity,
  Cpu,
  Eye,
  GitMerge,
  BarChart3,
  CheckCircle2,
  Database,
  Sliders,
  Stethoscope,
  Bed,
  Users,
  PieChart,
} from "lucide-react";
import { motion } from "framer-motion";
import Logo from "../components/Logo";
import CinematicHeroScroll from "../components/CinematicHeroScroll";

// ── Interactive Hero Network Canvas ──────────────────────────────────────────
function HeroNetworkCanvas() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let W = 0, H = 0, raf = 0;
    const resize = () => {
      W = canvas.width = canvas.offsetWidth;
      H = canvas.height = canvas.offsetHeight;
    };
    resize();
    window.addEventListener("resize", resize);

    const nodes = [
      { id: "PATIENT", label: "Patient Intake", x: 0.15, y: 0.5, color: "#38BDF8" },
      { id: "TRIAGE", label: "Triage Agent", x: 0.35, y: 0.25, color: "#00F0FF" },
      { id: "BED", label: "Bed Allocation", x: 0.35, y: 0.75, color: "#3B82F6" },
      { id: "DOCTOR", label: "Doctor Agent", x: 0.65, y: 0.25, color: "#10B981" },
      { id: "RESOURCE", label: "Resource Agent", x: 0.65, y: 0.75, color: "#F59E0B" },
      { id: "COORD", label: "Coordinator Hub", x: 0.85, y: 0.5, color: "#8B5CF6" },
    ];

    const edges = [
      [0, 1], [0, 2], [1, 5], [2, 5], [1, 3], [2, 4], [3, 5], [4, 5], [1, 2], [3, 4],
    ];

    let t = 0;
    const particles: { edge: number; progress: number; speed: number; color: string }[] = [];

    const draw = () => {
      ctx.clearRect(0, 0, W, H);
      t++;

      // Spawn data pulses
      if (t % 12 === 0) {
        const edgeIdx = Math.floor(Math.random() * edges.length);
        const sourceNode = nodes[edges[edgeIdx][0]];
        particles.push({
          edge: edgeIdx,
          progress: 0,
          speed: 0.012 + Math.random() * 0.008,
          color: sourceNode.color,
        });
      }

      // Draw background grid lines matching hospital digital grid
      ctx.save();
      ctx.strokeStyle = "rgba(56,189,248,0.05)";
      ctx.lineWidth = 1;
      const step = 36;
      for (let x = 0; x < W; x += step) {
        ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke();
      }
      for (let y = 0; y < H; y += step) {
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
      }
      ctx.restore();

      // Draw connecting lines
      edges.forEach(([u, v]) => {
        const nu = nodes[u];
        const nv = nodes[v];
        const x1 = nu.x * W, y1 = nu.y * H;
        const x2 = nv.x * W, y2 = nv.y * H;

        ctx.save();
        ctx.strokeStyle = "rgba(56,189,248,0.15)";
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
        ctx.stroke();
        ctx.restore();
      });

      // Update & draw particles
      for (let i = particles.length - 1; i >= 0; i--) {
        const p = particles[i];
        p.progress += p.speed;
        if (p.progress >= 1) {
          particles.splice(i, 1);
          continue;
        }

        const [u, v] = edges[p.edge];
        const nu = nodes[u];
        const nv = nodes[v];
        const px = nu.x * W + (nv.x * W - nu.x * W) * p.progress;
        const py = nu.y * H + (nv.y * H - nu.y * H) * p.progress;

        ctx.save();
        ctx.fillStyle = p.color;
        ctx.shadowColor = p.color;
        ctx.shadowBlur = 14;
        ctx.beginPath();
        ctx.arc(px, py, 3.5, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }

      // Draw nodes
      nodes.forEach((n, i) => {
        const nx = n.x * W;
        const ny = n.y * H;
        const pulse = 0.8 + 0.2 * Math.sin(t * 0.04 + i);

        // Halo
        const grd = ctx.createRadialGradient(nx, ny, 0, nx, ny, 36 * pulse);
        grd.addColorStop(0, n.color + "66");
        grd.addColorStop(0.6, n.color + "15");
        grd.addColorStop(1, "transparent");
        ctx.fillStyle = grd;
        ctx.beginPath();
        ctx.arc(nx, ny, 36 * pulse, 0, Math.PI * 2);
        ctx.fill();

        // Node circle
        ctx.save();
        ctx.fillStyle = "#0A1122";
        ctx.strokeStyle = n.color;
        ctx.lineWidth = 2;
        ctx.shadowColor = n.color;
        ctx.shadowBlur = 12;
        ctx.beginPath();
        ctx.arc(nx, ny, 14, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        ctx.restore();

        // Center dot
        ctx.fillStyle = n.color;
        ctx.beginPath();
        ctx.arc(nx, ny, 4, 0, Math.PI * 2);
        ctx.fill();

        // Label
        ctx.fillStyle = "#F8FAFC";
        ctx.font = "600 11px Inter, sans-serif";
        ctx.textAlign = "center";
        ctx.fillText(n.label, nx, ny + 28);
      });

      raf = requestAnimationFrame(draw);
    };
    draw();

    return () => {
      window.removeEventListener("resize", resize);
      cancelAnimationFrame(raf);
    };
  }, []);

  return <canvas ref={canvasRef} className="w-full h-full" />;
}

// ── 10-Stage Pipeline Steps ──────────────────────────────────────────────────
const STAGES = [
  { step: 1, title: "Dataset Ingestion & Auto-Mapping", desc: "Ingest CSV, JSON, FHIR or connect simulated hospital databases. Auto-maps columns to canonical hospital schemas.", color: "#38BDF8" },
  { step: 2, title: "Deterministic Validation & Anonymization", desc: "Enforce strict schema types and scrub HIPAA/GDPR identifiers deterministically before multi-agent reasoning.", color: "#38BDF8" },
  { step: 3, title: "Feature Extraction & Clinical Vectorization", desc: "Compute clinical urgency vectors, lab trend velocity, resource burden scores, and acuity embeddings.", color: "#38BDF8" },
  { step: 4, title: "Specialist Multi-Agent Ingestion", desc: "Distribute vectorized patient contexts asynchronously to Triage, Bed Allocation, Doctor Scheduling, and Resource agents.", color: "#3B82F6" },
  { step: 5, title: "Deterministic Safety Constraint Verification", desc: "Rigid mathematical validation checking physician max-duty hours, bed capacity ceilings, and drug contraindications.", color: "#10B981" },
  { step: 6, title: "Multi-Agent Dispute Resolution (Negotiation)", desc: "Coordinator Agent arbitrates competing proposals using constraint satisfaction and deterministic priority matrices.", color: "#8B5CF6" },
  { step: 7, title: "Reinforcement Learning Policy Optimization", desc: "Fine-tune agent negotiation policies using offline RL rewards (wait-time reduction, zero safety breaches).", color: "#8B5CF6" },
  { step: 8, title: "Explainable AI (XAI) Audit Trails", desc: "Generate SHAP feature attribution and clinical rationale trees for every hospital decision made.", color: "#38BDF8" },
  { step: 9, title: "Live Simulation Execution & State Update", desc: "Update simulated hospital bed occupancies, physician shifts, and triage queues in real-time.", color: "#38BDF8" },
  { step: 10, title: "Audit Logging, Compliance & Telemetry Export", desc: "Immutable audit logs streamed to hospital command center with complete cryptographic traceability.", color: "#10B981" },
];

// ── How It Works Data ────────────────────────────────────────────────────────
const HOW_IT_WORKS = [
  { num: "01", title: "Connect Any Hospital Dataset", desc: "Plug in raw emergency department CSVs, inpatient admissions, or EHR database dumps without pre-formatting.", icon: Database, color: "#38BDF8" },
  { num: "02", title: "Map & Normalize Schemas", desc: "Interactive UI maps disparate hospital columns to standardized patient, bed, doctor, and resource schemas.", icon: Sliders, color: "#38BDF8" },
  { num: "03", title: "Simulate Hospital Workload", desc: "Trigger accelerated or real-time patient arrival streams with dynamic acuity spikes and resource bottlenecks.", icon: Activity, color: "#3B82F6" },
  { num: "04", title: "Multi-Agent Consensus", desc: "Specialist AI agents negotiate bed placements, doctor assignments, and equipment priorities asynchronously.", icon: GitMerge, color: "#8B5CF6" },
  { num: "05", title: "Enforce Hard Safety Rules", desc: "Deterministic guardrails override any AI proposal that violates safety limits or staff maximum duty hours.", icon: ShieldCheck, color: "#10B981" },
  { num: "06", title: "Inspect Explainability Trails", desc: "Examine SHAP waterfall charts, patient risk factors, and agent communication logs for every decision.", icon: Eye, color: "#38BDF8" },
  { num: "07", title: "Evaluate Performance", desc: "Compare multi-agent throughput against baseline heuristic hospital algorithms with live metrics.", icon: BarChart3, color: "#10B981" },
];

// ── Specialist Agents Data ───────────────────────────────────────────────────
const AGENTS = [
  {
    id: "triage",
    name: "Triage Intelligence Agent",
    role: "Clinical Acuity & Urgency Scoring",
    color: "#00F0FF",
    icon: Stethoscope,
    status: "Active · Polling 50ms",
    desc: "Analyzes patient vitals, chief complaints, and lab flags to calculate ESI acuity scores with instant critical pathway escalations.",
    capabilities: ["Predictive ESI Leveling", "Vital Deterioration Detection", "Clinical Priority Queuing"],
  },
  {
    id: "bed",
    name: "Bed Allocation Agent",
    role: "Inpatient & ICU Capacity Orchestration",
    color: "#3B82F6",
    icon: Bed,
    status: "Active · 18/25 Beds Managed",
    desc: "Dynamically matches patient isolation requirements, equipment dependencies, and floor capacities to minimize admission boarding.",
    capabilities: ["Real-Time Bed State Matrix", "Isolation & Negative Pressure Checks", "Boarding Time Minimization"],
  },
  {
    id: "doctor",
    name: "Doctor Scheduling Agent",
    role: "Physician Shift & Specialty Matching",
    color: "#10B981",
    icon: Users,
    status: "Active · 12 MDs Scheduled",
    desc: "Optimizes on-call clinician assignments, prevents shift burnout, and matches rare sub-specialties to critical patient arrivals.",
    capabilities: ["Fatigue & Duty Hour Constraints", "Specialty Routing (Cardio, Trauma)", "Handover Continuity Tracking"],
  },
  {
    id: "resource",
    name: "Resource & Equipment Agent",
    role: "Critical Asset & OR Suite Allocation",
    color: "#F59E0B",
    icon: PieChart,
    status: "Active · 76% Asset Utilization",
    desc: "Monitors ventilators, infusion pumps, CT scanners, and operating suites to prevent downstream bottlenecks during high-intake spikes.",
    capabilities: ["Asset Reservation Locking", "Preventive Maintenance Windows", "Sterilization Turnaround Tracking"],
  },
  {
    id: "coordinator",
    name: "Coordinator Hub & Dispute Arbiter",
    role: "Global Consensus & Safety Arbitrator",
    color: "#8B5CF6",
    icon: Cpu,
    status: "Active · Zero Conflicts",
    desc: "Synthesizes multi-agent proposals, mediates bed/doctor resource contention, and invokes deterministic safety guardrails before execution.",
    capabilities: ["Asynchronous Message Bus", "Deterministic Constraint Checking", "Consensus Voting Protocols"],
  },
];

export default function Landing() {
  const [activeStage, setActiveStage] = useState(0);
  const [liveEvents, setLiveEvents] = useState([
    { time: "Just now", text: "Patient #8041 triaged -> ESI Level 2 (Emergent)", color: "#00F0FF" },
    { time: "4s ago", text: "Bed Allocation Agent reserved ICU-04 for Patient #8039", color: "#3B82F6" },
    { time: "11s ago", text: "Doctor Scheduler assigned Dr. Sarah Chen (Cardiology)", color: "#10B981" },
    { time: "19s ago", text: "Resource Agent locked CT Scanner Bay 2 for Trauma Intake", color: "#F59E0B" },
    { time: "28s ago", text: "Deterministic Guardrail: Verified 0 rule violations", color: "#8B5CF6" },
  ]);

  // Simulate live incoming events in command center preview
  useEffect(() => {
    const interval = setInterval(() => {
      const newItems = [
        { time: "Just now", text: `Patient #${Math.floor(8000 + Math.random() * 500)} triaged -> ESI Level ${Math.floor(1 + Math.random() * 4)}`, color: "#00F0FF" },
        { time: "3s ago", text: `Bed Agent allocated Bed #${Math.floor(1 + Math.random() * 25)} in Ward B`, color: "#3B82F6" },
      ];
      setLiveEvents((prev) => [...newItems, ...prev].slice(0, 8));
    }, 4500);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="min-h-screen text-ink selection:bg-cyan/20 selection:text-ink relative" style={{ background: "#080D1A" }}>
      {/* Top Navigation */}
      <header
        className="fixed top-0 left-0 right-0 z-50 flex items-center justify-between px-8 h-18 border-b border-[rgba(56,189,248,0.12)]"
        style={{ background: "rgba(8,13,26,0.85)", backdropFilter: "blur(20px)" }}
      >
        <Logo size="normal" />

        <nav className="hidden md:flex items-center gap-8 text-xs font-semibold text-slate-300">
          <a href="#framework" className="hover:text-cyan transition-colors">Framework</a>
          <a href="#pipeline" className="hover:text-cyan transition-colors">Pipeline</a>
          <a href="#how-it-works" className="hover:text-cyan transition-colors">How It Works</a>
          <a href="#agents" className="hover:text-cyan transition-colors">Agents</a>
          <a href="#command-center" className="hover:text-cyan transition-colors">Command Center</a>
        </nav>

        <div className="flex items-center gap-3">
          <Link to="/login" className="btn-secondary text-xs py-2 px-4">
            Sign In
          </Link>
          <Link to="/login" className="btn-primary text-xs py-2 px-4">
            <span>Enter MediOrchestrAI</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      </header>

      {/* ── CINEMATIC SCROLL-DRIVEN HERO SECTION ──────────────────────────── */}
      <CinematicHeroScroll />

      {/* ── MAIN CONTENT (Smoothly blends over the hero video with seamless dark gradient) ── */}
      <div className="relative z-10 bg-[#080D1A] overflow-hidden">
        {/* Soft Feathered Top Blend for 100% Seamless Transition from Video */}
        <div
          className="absolute top-0 left-0 right-0 h-32 pointer-events-none z-10"
          style={{ background: "linear-gradient(to bottom, transparent 0%, #080D1A 100%)" }}
        />

        {/* Cyber Hospital Grid Pattern Overlay */}
        <div className="absolute inset-0 bg-[linear-gradient(to_right,#38bdf80a_1px,transparent_1px),linear-gradient(to_bottom,#38bdf80a_1px,transparent_1px)] bg-[size:4rem_4rem] [mask-image:radial-gradient(ellipse_60%_50%_at_50%_0%,#000_70%,transparent_100%)] pointer-events-none" />

        {/* Ambient Glowing Background Beams */}
        <div className="absolute top-24 left-10 w-[500px] h-[500px] bg-cyan/15 rounded-full blur-[140px] pointer-events-none animate-pulse" />
        <div className="absolute top-[40%] right-10 w-[600px] h-[600px] bg-blue/15 rounded-full blur-[160px] pointer-events-none animate-pulse" />
        <div className="absolute bottom-40 left-1/3 w-[500px] h-[500px] bg-violet/15 rounded-full blur-[150px] pointer-events-none animate-pulse" />

        {/* ── FRAMEWORK ARCHITECTURE & LIVE MULTI-AGENT TOPOLOGY ─────────────── */}
        <section id="framework" className="relative py-24 px-6 lg:px-12 max-w-7xl mx-auto">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
            <div className="lg:col-span-6 space-y-6">
              <div
                className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full text-xs font-bold uppercase tracking-wider shadow-[0_0_20px_rgba(56,189,248,0.25)]"
                style={{
                  background: "rgba(56,189,248,0.12)",
                  border: "1px solid rgba(56,189,248,0.35)",
                  color: "#38BDF8",
                }}
              >
                <Cpu className="w-3.5 h-3.5" />
                <span>SPECIALIZED AGENT ARCHITECTURE</span>
              </div>

              <h2
                className="font-display font-extrabold leading-[1.08] tracking-tight text-white drop-shadow-md"
                style={{ fontSize: "clamp(30px, 4vw, 54px)" }}
              >
                Five Specialist Agents.
                <br />
                <span
                  style={{
                    background: "linear-gradient(135deg, #FFFFFF 0%, #38BDF8 50%, #60A5FA 100%)",
                    WebkitBackgroundClip: "text",
                    WebkitTextFillColor: "transparent",
                  }}
                >
                  One Unified Hospital Decision.
                </span>
              </h2>

              <p className="text-sm lg:text-base leading-relaxed text-slate-300">
                Unlike static scheduling software, MediOrchestrAI deploys autonomous specialists that negotiate via
                an asynchronous message bus. Conflicts between physician schedules and ICU bed limits are resolved
                deterministically with mathematical safety verification.
              </p>

              <div className="grid grid-cols-3 gap-4 pt-6 border-t border-[rgba(56,189,248,0.15)]">
                <div>
                  <p className="font-display font-extrabold text-2xl text-cyan drop-shadow-[0_0_15px_rgba(56,189,248,0.4)]">56.7%</p>
                  <p className="label-caps text-[10px] mt-1 text-slate-400">Wait Reduction</p>
                </div>
                <div>
                  <p className="font-display font-extrabold text-2xl text-emerald drop-shadow-[0_0_15px_rgba(16,185,129,0.4)]">0.0%</p>
                  <p className="label-caps text-[10px] mt-1 text-slate-400">Violations</p>
                </div>
                <div>
                  <p className="font-display font-extrabold text-2xl text-violet drop-shadow-[0_0_15px_rgba(139,92,246,0.4)]">100%</p>
                  <p className="label-caps text-[10px] mt-1 text-slate-400">Explainable</p>
                </div>
              </div>
            </div>

            {/* Interactive Topology Canvas */}
            <div
              className="lg:col-span-6 h-[440px] rounded-3xl relative overflow-hidden shadow-[0_0_50px_rgba(56,189,248,0.15)]"
              style={{
                background: "linear-gradient(135deg, rgba(14,23,42,0.9) 0%, rgba(8,13,26,0.98) 100%)",
                border: "1px solid rgba(56,189,248,0.25)",
              }}
            >
              <HeroNetworkCanvas />
              <div className="absolute bottom-4 left-5 right-5 flex items-center justify-between pointer-events-none">
                <span className="label-caps text-[10px] text-cyan font-extrabold tracking-wider">Live Multi-Agent Topology</span>
                <span className="label-caps text-[10px] text-slate-400">Continuous Consensus</span>
              </div>
            </div>
          </div>
        </section>

        {/* ── PINNED SCROLL ANIMATION: 10-STAGE ORCHESTRATION PIPELINE ──────── */}
        <section id="pipeline" className="py-24 px-6 lg:px-12 max-w-7xl mx-auto border-t border-[rgba(56,189,248,0.12)]">
          <div className="text-center max-w-2xl mx-auto mb-16 space-y-3">
            <span className="label-caps text-cyan drop-shadow-[0_0_10px_rgba(56,189,248,0.4)]">Step-by-Step Architecture</span>
            <h2 className="font-display font-extrabold text-3xl lg:text-5xl text-white">
              From Raw Data to Real-Time Action
            </h2>
            <p className="text-sm text-slate-300">
              Inspect the 10-stage deterministic pipeline executing across every ingested hospital dataset.
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
            {/* Stage list buttons */}
            <div className="lg:col-span-5 space-y-2">
              {STAGES.map((s, idx) => (
                <button
                  key={s.step}
                  onClick={() => setActiveStage(idx)}
                  className="w-full text-left p-4 rounded-xl transition-all flex items-center justify-between group cursor-pointer"
                  style={{
                    background: activeStage === idx ? "linear-gradient(90deg, rgba(56,189,248,0.18) 0%, rgba(37,99,235,0.18) 100%)" : "rgba(14,23,42,0.7)",
                    border: activeStage === idx ? "1px solid #38BDF8" : "1px solid rgba(56,189,248,0.15)",
                    boxShadow: activeStage === idx ? "0 0 25px rgba(56,189,248,0.25)" : "none",
                  }}
                >
                  <div className="flex items-center gap-3">
                    <span
                      className="font-mono text-xs font-bold w-6 h-6 rounded-lg flex items-center justify-center transition-all"
                      style={{
                        background: activeStage === idx ? "#38BDF8" : "rgba(56,189,248,0.12)",
                        color: activeStage === idx ? "#080D1A" : "#94A3B8",
                        boxShadow: activeStage === idx ? "0 0 12px #38BDF8" : "none",
                      }}
                    >
                      {s.step}
                    </span>
                    <div>
                      <p className="text-sm font-bold text-white">{s.title}</p>
                      <p className="text-xs text-slate-400 truncate max-w-[240px]">{s.desc}</p>
                    </div>
                  </div>
                  <ArrowRight
                    className="w-4 h-4 transition-transform group-hover:translate-x-1"
                    style={{ color: activeStage === idx ? "#38BDF8" : "#64748B" }}
                  />
                </button>
              ))}
            </div>

            {/* Interactive stage visual preview */}
            <div
              className="lg:col-span-7 rounded-3xl p-8 sticky top-28 space-y-6 shadow-[0_20px_60px_rgba(0,10,30,0.8)]"
              style={{
                background: "linear-gradient(135deg, rgba(14,23,42,0.92) 0%, rgba(8,13,26,0.98) 100%)",
                border: "1px solid rgba(56,189,248,0.25)",
              }}
            >
              <div className="flex items-center justify-between pb-4 border-b border-[rgba(56,189,248,0.15)]">
                <div>
                  <span className="label-caps text-cyan">Stage 0{STAGES[activeStage].step} Execution</span>
                  <h3 className="font-display text-2xl font-bold text-white mt-1">
                    {STAGES[activeStage].title}
                  </h3>
                </div>
                <span className="badge badge-cyan shadow-[0_0_15px_rgba(56,189,248,0.3)]">Active Pipeline State</span>
              </div>

              <p className="text-sm text-slate-300 leading-relaxed">
                {STAGES[activeStage].desc}
              </p>

              {/* Dynamic visual representation based on active stage */}
              <div
                className="p-6 rounded-2xl font-mono text-xs space-y-3 shadow-inner"
                style={{ background: "rgba(8,13,26,0.95)", border: "1px solid rgba(56,189,248,0.2)" }}
              >
                <div className="flex items-center justify-between text-slate-400 pb-2 border-b border-[rgba(56,189,248,0.1)]">
                  <span>Telemetry Status: <span className="text-emerald font-bold">LIVE</span></span>
                  <span className="text-cyan">Process Thread #0{activeStage + 1}</span>
                </div>
                <div className="space-y-1.5">
                  <p className="text-cyan font-bold drop-shadow-[0_0_8px_rgba(56,189,248,0.5)]">{`> EXECUTE_STAGE_${STAGES[activeStage].step}: ${STAGES[activeStage].title.toUpperCase()}`}</p>
                  <p className="text-slate-300">{`> Input Vector: [Hospital ID: METRO-GEN-02, Records: 142]`}</p>
                  <p className="text-emerald">{`> Constraint Check: 0 Guardrail Violations Detected`}</p>
                  <p className="text-violet">{`> Agent Consensus Rate: 98.5%`}</p>
                </div>
              </div>

              <div className="flex items-center justify-between pt-4">
                <button
                  disabled={activeStage === 0}
                  onClick={() => setActiveStage((p) => Math.max(0, p - 1))}
                  className="btn-secondary text-xs"
                >
                  Previous Stage
                </button>
                <button
                  disabled={activeStage === STAGES.length - 1}
                  onClick={() => setActiveStage((p) => Math.min(STAGES.length - 1, p + 1))}
                  className="btn-primary text-xs"
                >
                  Next Stage <ArrowRight className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          </div>
        </section>

        {/* ── HOW IT WORKS SECTION ───────────────────────────────────────────── */}
        <section id="how-it-works" className="py-24 px-6 lg:px-12 max-w-7xl mx-auto border-t border-[rgba(56,189,248,0.12)]">
          <div className="text-center max-w-2xl mx-auto mb-16 space-y-3">
            <span className="label-caps text-cyan drop-shadow-[0_0_10px_rgba(56,189,248,0.4)]">Platform Workflow</span>
            <h2 className="font-display font-extrabold text-3xl lg:text-5xl text-white">
              How MediOrchestrAI Works
            </h2>
            <p className="text-sm text-slate-300">
              Seven foundational steps turning raw healthcare datasets into coordinated, safe hospital decisions.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {HOW_IT_WORKS.map((h) => {
              const Icon = h.icon;
              return (
                <div
                  key={h.num}
                  className="p-8 rounded-2xl space-y-4 transition-all duration-300 hover:-translate-y-1.5 group cursor-pointer"
                  style={{
                    background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)",
                    border: "1px solid rgba(56,189,248,0.2)",
                    boxShadow: "0 10px 30px rgba(0,0,0,0.5)",
                  }}
                >
                  <div className="flex items-center justify-between">
                    <div
                      className="w-12 h-12 rounded-xl flex items-center justify-center shadow-lg transition-transform group-hover:scale-110"
                      style={{ background: `${h.color}20`, border: `1px solid ${h.color}50` }}
                    >
                      <Icon className="w-5 h-5" style={{ color: h.color }} />
                    </div>
                    <span className="font-mono font-extrabold text-xl" style={{ color: "rgba(56,189,248,0.4)" }}>{h.num}</span>
                  </div>
                  <h3 className="font-display font-bold text-lg text-white group-hover:text-cyan transition-colors">{h.title}</h3>
                  <p className="text-xs text-slate-300 leading-relaxed">{h.desc}</p>
                </div>
              );
            })}
          </div>
        </section>

        {/* ── AGENT SHOWCASE ─────────────────────────────────────────────────── */}
        <section id="agents" className="py-24 px-6 lg:px-12 max-w-7xl mx-auto border-t border-[rgba(56,189,248,0.12)]">
          <div className="text-center max-w-2xl mx-auto mb-16 space-y-3">
            <span className="label-caps text-cyan drop-shadow-[0_0_10px_rgba(56,189,248,0.4)]">Specialist Intelligence Network</span>
            <h2 className="font-display font-extrabold text-3xl lg:text-5xl text-white">
              Autonomous Specialist Agents
            </h2>
            <p className="text-sm text-slate-300">
              5 dedicated AI agents collaborating continuously across every hospital department.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {AGENTS.map((agent) => {
              const Icon = agent.icon;
              return (
                <div
                  key={agent.id}
                  className="p-8 rounded-3xl space-y-5 flex flex-col justify-between transition-all duration-300 hover:-translate-y-2 group cursor-pointer"
                  style={{
                    background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)",
                    border: `1px solid ${agent.color}40`,
                    boxShadow: `0 0 35px ${agent.color}15`,
                  }}
                >
                  <div>
                    <div className="flex items-center justify-between mb-4">
                      <div
                        className="w-12 h-12 rounded-xl flex items-center justify-center transition-transform group-hover:scale-110 shadow-lg"
                        style={{ background: `${agent.color}20`, border: `1px solid ${agent.color}50` }}
                      >
                        <Icon className="w-6 h-6" style={{ color: agent.color }} />
                      </div>
                      <span
                        className="text-[10px] font-bold px-2.5 py-1 rounded-full uppercase tracking-wider shadow-sm"
                        style={{ background: `${agent.color}20`, color: agent.color, border: `1px solid ${agent.color}40` }}
                      >
                        {agent.status}
                      </span>
                    </div>
                    <h3 className="font-display font-bold text-xl text-white group-hover:text-cyan transition-colors">{agent.name}</h3>
                    <p className="label-caps text-[10px] mt-1" style={{ color: agent.color }}>
                      {agent.role}
                    </p>
                    <p className="text-xs text-slate-300 leading-relaxed mt-4">{agent.desc}</p>
                  </div>

                  <div className="pt-4 border-t border-[rgba(56,189,248,0.15)] space-y-2">
                    <span className="label-caps text-[9px] text-slate-400">Capabilities</span>
                    <ul className="text-xs space-y-1.5 text-slate-200">
                      {agent.capabilities.map((c, i) => (
                        <li key={i} className="flex items-center gap-2">
                          <CheckCircle2 className="w-3.5 h-3.5" style={{ color: agent.color }} />
                          <span>{c}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        {/* ── REAL-TIME HOSPITAL COMMAND CENTER PREVIEW & EVENT STREAM ───────── */}
        <section id="command-center" className="py-24 px-6 lg:px-12 max-w-7xl mx-auto border-t border-[rgba(56,189,248,0.12)]">
          <div className="text-center max-w-2xl mx-auto mb-16 space-y-3">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-warning/10 text-warning border border-warning/30 shadow-[0_0_15px_rgba(245,158,11,0.2)]">
              <span className="live-dot" /> SIMULATION ENVIRONMENT PREVIEW
            </div>
            <h2 className="font-display font-extrabold text-3xl lg:text-5xl text-white">
              Hospital Command Center
            </h2>
            <p className="text-sm text-slate-300">
              Live telemetry stream coordinating active patients, available beds, and agent decisions.
            </p>
          </div>

          {/* Live Metrics Bar */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
            <div className="p-6 rounded-2xl shadow-lg" style={{ background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)", border: "1px solid rgba(56,189,248,0.2)" }}>
              <span className="label-caps text-slate-400">Active Patients</span>
              <p className="font-display font-extrabold text-3xl text-cyan mt-1 drop-shadow-[0_0_12px_rgba(56,189,248,0.4)]">142</p>
              <p className="text-[10px] text-slate-400 mt-1">Hospital-wide intake</p>
            </div>
            <div className="p-6 rounded-2xl shadow-lg" style={{ background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)", border: "1px solid rgba(239,68,68,0.3)" }}>
              <span className="label-caps text-critical">Critical Cases</span>
              <p className="font-display font-extrabold text-3xl text-critical mt-1 drop-shadow-[0_0_12px_rgba(239,68,68,0.4)]">12</p>
              <p className="text-[10px] text-slate-400 mt-1">Priority P1 Immediate</p>
            </div>
            <div className="p-6 rounded-2xl shadow-lg" style={{ background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)", border: "1px solid rgba(56,189,248,0.2)" }}>
              <span className="label-caps text-slate-400">Bed Capacity</span>
              <p className="font-display font-extrabold text-3xl text-white mt-1">18 / 25</p>
              <p className="text-[10px] text-slate-400 mt-1">Beds available</p>
            </div>
            <div className="p-6 rounded-2xl shadow-lg" style={{ background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)", border: "1px solid rgba(16,185,129,0.3)" }}>
              <span className="label-caps text-emerald">Resource Capacity</span>
              <p className="font-display font-extrabold text-3xl text-emerald mt-1 drop-shadow-[0_0_12px_rgba(16,185,129,0.4)]">76%</p>
              <p className="text-[10px] text-slate-400 mt-1">Ventilators & surgical suites</p>
            </div>
          </div>

          {/* Live Event Stream */}
          <div
            className="rounded-3xl p-6 lg:p-8 space-y-6 shadow-[0_20px_60px_rgba(0,10,30,0.8)]"
            style={{ background: "linear-gradient(135deg, rgba(14,23,42,0.92) 0%, rgba(8,13,26,0.98) 100%)", border: "1px solid rgba(56,189,248,0.25)" }}
          >
            <div className="flex items-center justify-between pb-4 border-b border-[rgba(56,189,248,0.15)]">
              <div className="flex items-center gap-2.5">
                <span className="live-dot" />
                <h3 className="font-display text-base font-bold text-white">Real-Time Event Stream</h3>
              </div>
              <span className="label-caps font-mono text-cyan">Telemetry polling: active</span>
            </div>

            <div className="space-y-2.5 font-mono text-xs">
              {liveEvents.map((ev, i) => (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="flex items-center justify-between p-3.5 rounded-xl transition-colors hover:bg-white/[0.04]"
                  style={{ background: "rgba(8,13,26,0.8)", border: "1px solid rgba(56,189,248,0.15)" }}
                >
                  <div className="flex items-center gap-3 truncate">
                    <span className="text-slate-400 text-[11px]">{ev.time}</span>
                    <span className="w-1.5 h-1.5 rounded-full" style={{ background: ev.color, boxShadow: `0 0 6px ${ev.color}` }} />
                    <span className="font-semibold" style={{ color: ev.color }}>{ev.text}</span>
                  </div>
                  <span className="label-caps text-[9px] text-slate-400 flex-shrink-0">PROCESSED</span>
                </motion.div>
              ))}
            </div>
          </div>
        </section>

        {/* ── FOOTER ─────────────────────────────────────────────────────────── */}
        <footer className="border-t border-[rgba(56,189,248,0.15)] py-16 px-6 lg:px-12 max-w-7xl mx-auto">
          <div className="flex flex-col md:flex-row items-center justify-between gap-8">
            <Logo size="normal" />

            <p className="text-xs text-slate-400 text-center md:text-left">
              Research Simulation Prototype · Dataset-Agnostic Hospital AI Experimentation Platform
            </p>

            <div className="flex items-center gap-6 text-xs font-semibold text-slate-400">
              <Link to="/login" className="hover:text-cyan transition-colors">Sign In</Link>
              <Link to="/signup" className="hover:text-cyan transition-colors">Join Hospital</Link>
              <Link to="/register-hospital" className="hover:text-cyan transition-colors">Register Hospital</Link>
            </div>
          </div>
        </footer>
      </div>
    </div>
  );
}
