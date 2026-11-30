import { useEffect, useRef, useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { Eye, EyeOff } from "lucide-react";
import { motion } from "framer-motion";
import { login } from "../api/auth";
import { useAuthStore } from "../stores/authStore";

// ── Canvas particle network ──────────────────────────────────────────────────
function ParticleNet({ className = "" }: { className?: string }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let W = 0, H = 0, raf = 0;
    const nodes: { x: number; y: number; vx: number; vy: number; label: string; r: number }[] = [];
    const LABELS = ["TRIAGE", "BED", "DOCTOR", "RESOURCE", "COORD", "SAFETY", "XAI", "DATA"];
    const COLORS = ["#22D3EE", "#3B82F6", "#10B981", "#F59E0B", "#7C3AED", "#EF4444", "#A78BFA", "#22D3EE"];

    const resize = () => {
      W = canvas.width = canvas.offsetWidth;
      H = canvas.height = canvas.offsetHeight;
    };
    resize();
    window.addEventListener("resize", resize);

    // init nodes
    LABELS.forEach((label) => {
      nodes.push({
        x: Math.random() * W,
        y: Math.random() * H,
        vx: (Math.random() - 0.5) * 0.4,
        vy: (Math.random() - 0.5) * 0.4,
        label,
        r: 4,
      });
    });

    let t = 0;
    const draw = () => {
      ctx.clearRect(0, 0, W, H);
      t++;

      // connections
      for (let i = 0; i < nodes.length; i++) {
        for (let j = i + 1; j < nodes.length; j++) {
          const dx = nodes[j].x - nodes[i].x;
          const dy = nodes[j].y - nodes[i].y;
          const dist = Math.sqrt(dx * dx + dy * dy);
          if (dist < 160) {
            ctx.save();
            ctx.globalAlpha = (1 - dist / 160) * 0.25;
            ctx.strokeStyle = "#22D3EE";
            ctx.lineWidth = 0.8;
            ctx.beginPath();
            ctx.moveTo(nodes[i].x, nodes[i].y);
            ctx.lineTo(nodes[j].x, nodes[j].y);
            ctx.stroke();
            ctx.restore();
          }
        }
      }

      // nodes
      nodes.forEach((n, i) => {
        n.x += n.vx;
        n.y += n.vy;
        if (n.x < 0 || n.x > W) n.vx *= -1;
        if (n.y < 0 || n.y > H) n.vy *= -1;

        const pulse = 0.7 + 0.3 * Math.sin(t * 0.02 + i);
        const grd = ctx.createRadialGradient(n.x, n.y, 0, n.x, n.y, 18 * pulse);
        grd.addColorStop(0, COLORS[i % COLORS.length] + "CC");
        grd.addColorStop(1, "transparent");
        ctx.fillStyle = grd;
        ctx.beginPath();
        ctx.arc(n.x, n.y, 18 * pulse, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = COLORS[i % COLORS.length];
        ctx.beginPath();
        ctx.arc(n.x, n.y, 3.5, 0, Math.PI * 2);
        ctx.fill();
      });

      raf = requestAnimationFrame(draw);
    };
    draw();

    return () => {
      window.removeEventListener("resize", resize);
      cancelAnimationFrame(raf);
    };
  }, []);

  return <canvas ref={canvasRef} className={`${className} w-full h-full`} />;
}

// ── Login Page ───────────────────────────────────────────────────────────────
export default function Login() {
  const navigate = useNavigate();
  const setSession = useAuthStore((s) => s.setSession);
  const [hospitalCode, setHospitalCode] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  const mutation = useMutation({
    mutationFn: login,
    onSuccess: (data) => {
      setSession(data);
      navigate("/dashboard");
    },
  });

  return (
    <div
      className="min-h-screen w-full flex"
      style={{ background: "#05070A", color: "#F4F7FA" }}
    >
      {/* Left — animated canvas panel */}
      <section className="hidden lg:flex w-1/2 relative overflow-hidden flex-col">
        {/* Canvas */}
        <ParticleNet className="absolute inset-0 opacity-60" />

        {/* Gradient overlays */}
        <div className="absolute inset-0 bg-gradient-to-br from-cyan/5 via-transparent to-violet/5" />
        <div className="absolute right-0 top-0 bottom-0 w-px" style={{ background: "rgba(255,255,255,0.05)" }} />

        {/* Content */}
        <div className="relative z-10 flex flex-col h-full p-12">
          {/* Logo top-left */}
          <div>
            <div className="flex items-center gap-2.5">
              <div
                className="w-9 h-9 rounded-xl flex items-center justify-center"
                style={{
                  background: "rgba(34,211,238,0.12)",
                  border: "1px solid rgba(34,211,238,0.25)",
                  boxShadow: "0 0 24px rgba(34,211,238,0.12)",
                }}
              >
                <span className="text-cyan font-bold text-sm">M</span>
              </div>
              <span className="font-display font-extrabold text-base">
                MediOrchestr
                <span
                  style={{
                    background: "linear-gradient(135deg, #22D3EE, #3B82F6)",
                    WebkitBackgroundClip: "text",
                    WebkitTextFillColor: "transparent",
                  }}
                >
                  AI
                </span>
              </span>
            </div>
          </div>

          {/* Center hero text */}
          <div className="flex-1 flex items-center">
            <div className="space-y-6">
              <div
                className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-bold uppercase tracking-wider"
                style={{
                  background: "rgba(34,211,238,0.08)",
                  border: "1px solid rgba(34,211,238,0.18)",
                  color: "#22D3EE",
                }}
              >
                <span className="live-dot" />
                System Online
              </div>

              <h2
                className="font-display font-extrabold leading-[1.05] tracking-tight"
                style={{ fontSize: "clamp(32px, 4vw, 52px)" }}
              >
                Enter the
                <br />
                <span
                  style={{
                    background: "linear-gradient(135deg, #22D3EE 0%, #3B82F6 50%, #A78BFA 100%)",
                    WebkitBackgroundClip: "text",
                    WebkitTextFillColor: "transparent",
                  }}
                >
                  Orchestration
                  <br />
                  Layer
                </span>
              </h2>

              <p className="text-sm leading-relaxed max-w-sm" style={{ color: "#8B96A5" }}>
                Trustworthy multi-agent intelligence for real-time hospital-wide decision support.
              </p>

              <div className="flex items-center gap-6 pt-2">
                {["Coordinate", "Explain", "Optimize"].map((word, i) => (
                  <div key={word} className="flex items-center gap-2">
                    {i > 0 && <span className="w-1 h-1 rounded-full" style={{ background: "#55616E" }} />}
                    <span
                      className="text-xs font-bold uppercase tracking-widest"
                      style={{ color: "#22D3EE", opacity: 0.8 }}
                    >
                      {word}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Bottom caption */}
          <div>
            <p className="text-xs font-mono" style={{ color: "#55616E" }}>
              Dataset-Agnostic Hospital AI Experimentation Platform
            </p>
          </div>
        </div>
      </section>

      {/* Right — login form */}
      <main className="w-full lg:w-1/2 flex items-center justify-center p-6 sm:p-12">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
          className="w-full max-w-[400px]"
        >
          {/* Mobile logo */}
          <div className="lg:hidden mb-8 flex items-center gap-2.5">
            <div
              className="w-8 h-8 rounded-xl flex items-center justify-center"
              style={{ background: "rgba(34,211,238,0.12)", border: "1px solid rgba(34,211,238,0.25)" }}
            >
              <span className="text-cyan font-bold text-sm">M</span>
            </div>
            <span className="font-display font-extrabold text-base text-ink">MediOrchestrAI</span>
          </div>

          {/* Header */}
          <div className="mb-8">
            <p
              className="text-xs font-bold uppercase tracking-widest mb-3"
              style={{ color: "#22D3EE" }}
            >
              Secure Access
            </p>
            <h1 className="font-display font-extrabold text-2xl text-ink mb-2">Welcome Back</h1>
            <p className="text-sm" style={{ color: "#8B96A5" }}>
              Sign in to your hospital intelligence workspace.
            </p>
          </div>

          {/* Form */}
          <form
            className="space-y-4"
            onSubmit={(e) => {
              e.preventDefault();
              mutation.mutate({ email, password, hospital_code: hospitalCode });
            }}
          >
            <div className="space-y-1.5">
              <label className="label-caps">Organization / Hospital ID</label>
              <input
                className="field"
                placeholder="HOSP-8472"
                value={hospitalCode}
                onChange={(e) => setHospitalCode(e.target.value)}
                required
              />
            </div>
            <div className="space-y-1.5">
              <label className="label-caps">Work Email</label>
              <input
                type="email"
                className="field"
                placeholder="name@hospital.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <label className="label-caps">Password</label>
                <Link
                  to="/forgot-password"
                  className="text-xs font-medium hover:text-cyan transition-colors"
                  style={{ color: "#8B96A5" }}
                >
                  Forgot password?
                </Link>
              </div>
              <div className="relative">
                <input
                  type={showPassword ? "text" : "password"}
                  className="field pr-12"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 hover:text-ink transition-colors"
                  style={{ color: "#55616E" }}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            {mutation.isError && (
              <motion.div
                initial={{ opacity: 0, y: -4 }}
                animate={{ opacity: 1, y: 0 }}
                className="px-3 py-2.5 rounded-lg text-xs font-medium"
                style={{ background: "rgba(239,68,68,0.08)", border: "1px solid rgba(239,68,68,0.2)", color: "#EF4444" }}
              >
                Invalid credentials or organization ID. Please try again.
              </motion.div>
            )}

            <div className="pt-2">
              <button
                type="submit"
                disabled={mutation.isPending}
                className="btn-primary w-full py-3 text-sm"
              >
                {mutation.isPending ? (
                  <span className="flex items-center gap-2">
                    <span className="w-3.5 h-3.5 border-2 border-current border-t-transparent rounded-full animate-spin" />
                    Authenticating…
                  </span>
                ) : (
                  "Sign In Securely"
                )}
              </button>
            </div>
          </form>

          {/* Footer */}
          <div className="mt-6 pt-6 text-center text-sm" style={{ borderTop: "1px solid rgba(255,255,255,0.06)" }}>
            <p style={{ color: "#8B96A5" }}>
              New to MediOrchestrAI?{" "}
              <Link to="/signup" className="font-semibold text-cyan hover:underline">
                Create Account
              </Link>
            </p>
          </div>
        </motion.div>
      </main>
    </div>
  );
}
