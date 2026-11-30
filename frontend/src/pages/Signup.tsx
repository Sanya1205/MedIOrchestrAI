import { Link } from "react-router-dom";
import { Network, Building2, ArrowRight } from "lucide-react";
import { motion } from "framer-motion";
import { staggerContainer, staggerItem } from "../design-system/animations";

const OPTIONS = [
  {
    to: "/signup/join",
    icon: Network,
    title: "Hospital Staff",
    sub: "Existing Organization",
    desc: "Join your clinical team's active workspace. You'll need an Organization ID from your administrator.",
    cta: "Continue to join",
    accent: "#22D3EE",
    border: "rgba(34,211,238,0.2)",
    bg: "rgba(34,211,238,0.06)",
    iconBg: "rgba(34,211,238,0.1)",
    iconColor: "#22D3EE",
  },
  {
    to: "/register-hospital",
    icon: Building2,
    title: "Register New Hospital",
    sub: "New Organization",
    desc: "Initiate an enterprise workspace for your facility. Set up multi-agent AI orchestration and digital twin simulations.",
    cta: "Initiate registration",
    accent: "#A78BFA",
    border: "rgba(167,139,250,0.2)",
    bg: "rgba(167,139,250,0.06)",
    iconBg: "rgba(124,58,237,0.12)",
    iconColor: "#A78BFA",
  },
];

export default function Signup() {
  return (
    <div className="min-h-screen flex flex-col" style={{ background: "#05070A", color: "#F4F7FA" }}>
      {/* Header */}
      <header
        className="flex items-center justify-between px-8 h-16 flex-shrink-0"
        style={{ borderBottom: "1px solid rgba(255,255,255,0.05)" }}
      >
        <div className="flex items-center gap-2.5">
          <div
            className="w-7 h-7 rounded-lg flex items-center justify-center"
            style={{ background: "rgba(34,211,238,0.12)", border: "1px solid rgba(34,211,238,0.25)" }}
          >
            <span className="text-cyan font-bold text-xs">M</span>
          </div>
          <span className="font-display font-extrabold text-sm">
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
        <p className="text-sm" style={{ color: "#8B96A5" }}>
          Already have an account?{" "}
          <Link to="/login" className="font-semibold text-cyan hover:underline">
            Sign In
          </Link>
        </p>
      </header>

      {/* Main */}
      <main className="flex-1 flex flex-col items-center justify-center px-6 py-16">
        {/* Hero */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.55, ease: [0.16, 1, 0.3, 1] }}
          className="text-center mb-14 max-w-2xl"
        >
          <p
            className="text-xs font-bold uppercase tracking-widest mb-4"
            style={{ color: "#22D3EE" }}
          >
            Get Started
          </p>
          <h1
            className="font-display font-extrabold leading-tight tracking-tight mb-5"
            style={{ fontSize: "clamp(28px, 4vw, 48px)" }}
          >
            Build the Next Layer of
            <br />
            <span
              style={{
                background: "linear-gradient(135deg, #22D3EE 0%, #3B82F6 50%, #A78BFA 100%)",
                WebkitBackgroundClip: "text",
                WebkitTextFillColor: "transparent",
              }}
            >
              Intelligent Healthcare
            </span>
          </h1>
          <p className="text-base leading-relaxed" style={{ color: "#8B96A5" }}>
            Join your clinical team or register your organization to start orchestrating precision medical AI.
          </p>
        </motion.div>

        {/* Option Cards */}
        <motion.div
          variants={staggerContainer}
          initial="hidden"
          animate="visible"
          className="grid grid-cols-1 md:grid-cols-2 gap-5 w-full max-w-3xl"
        >
          {OPTIONS.map((opt) => {
            const Icon = opt.icon;
            return (
              <motion.div key={opt.to} variants={staggerItem}>
                <Link
                  to={opt.to}
                  className="block group h-full"
                  style={{ textDecoration: "none" }}
                >
                  <div
                    className="h-full flex flex-col p-8 rounded-2xl transition-all duration-300"
                    style={{
                      background: "rgba(17,22,29,0.7)",
                      border: "1px solid rgba(255,255,255,0.07)",
                      backdropFilter: "blur(16px)",
                    }}
                    onMouseEnter={(e) => {
                      (e.currentTarget as HTMLElement).style.background = opt.bg;
                      (e.currentTarget as HTMLElement).style.borderColor = opt.border;
                    }}
                    onMouseLeave={(e) => {
                      (e.currentTarget as HTMLElement).style.background = "rgba(17,22,29,0.7)";
                      (e.currentTarget as HTMLElement).style.borderColor = "rgba(255,255,255,0.07)";
                    }}
                  >
                    <div
                      className="w-12 h-12 rounded-xl flex items-center justify-center mb-7"
                      style={{ background: opt.iconBg, border: `1px solid ${opt.border}` }}
                    >
                      <Icon className="w-5 h-5" style={{ color: opt.iconColor }} strokeWidth={2} />
                    </div>
                    <p className="label-caps mb-1" style={{ color: opt.accent }}>
                      {opt.sub}
                    </p>
                    <h3
                      className="font-display text-xl font-bold mb-3 text-ink"
                    >
                      {opt.title}
                    </h3>
                    <p className="text-sm leading-relaxed flex-1 mb-8" style={{ color: "#8B96A5" }}>
                      {opt.desc}
                    </p>
                    <div
                      className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider"
                      style={{ color: opt.accent }}
                    >
                      <span>{opt.cta}</span>
                      <ArrowRight className="w-3.5 h-3.5 transition-transform group-hover:translate-x-1" />
                    </div>
                  </div>
                </Link>
              </motion.div>
            );
          })}
        </motion.div>

        <p
          className="mt-16 text-[10px] uppercase tracking-widest"
          style={{ color: "rgba(85,97,110,0.6)" }}
        >
          Research Simulation Prototype — Not for Clinical Use
        </p>
      </main>
    </div>
  );
}
