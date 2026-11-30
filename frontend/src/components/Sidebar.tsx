import { NavLink, useNavigate } from "react-router-dom";
import { useState } from "react";
import {
  LayoutDashboard,
  UserPlus,
  Share2,
  ShieldCheck,
  Eye,
  UploadCloud,
  Brain,
  LogOut,
  ChevronRight,
} from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import Logo from "./Logo";
import { useAuthStore } from "../stores/authStore";
import { logout as logoutApi } from "../api/auth";

interface NavItem {
  to: string;
  label: string;
  icon: typeof LayoutDashboard;
  allow?: string[];
}

interface NavGroup {
  groupLabel: string;
  items: NavItem[];
}

const NAV_GROUPS: NavGroup[] = [
  {
    groupLabel: "Clinical",
    items: [
      { to: "/dashboard", label: "Command Center", icon: LayoutDashboard },
      { to: "/patients", label: "Patient Intake", icon: UserPlus },
    ],
  },
  {
    groupLabel: "Intelligence",
    items: [
      { to: "/multi-agent-center", label: "Multi-Agent", icon: Share2 },
      { to: "/safety", label: "Safety & Trust", icon: ShieldCheck },
      { to: "/xai", label: "Explainability", icon: Eye },
      { to: "/rl-engine", label: "RL Engine", icon: Brain },
    ],
  },
  {
    groupLabel: "Platform",
    items: [
      {
        to: "/data-integration",
        label: "Data Integration",
        icon: UploadCloud,
        allow: ["HOSPITAL_ADMIN", "DATA_MANAGER"],
      },
    ],
  },
];

export default function Sidebar() {
  const [expanded, setExpanded] = useState(false);
  const role = useAuthStore((s) => s.role);
  const fullName = useAuthStore((s) => s.fullName);
  const hospitalCode = useAuthStore((s) => s.hospitalCode);
  const clearSession = useAuthStore((s) => s.clearSession);
  const navigate = useNavigate();

  const handleLogout = async () => {
    try { await logoutApi(); } catch { /* stale */ }
    clearSession();
    navigate("/login", { replace: true });
  };

  const initials = fullName?.split(" ").map((p) => p[0]).slice(0, 2).join("") || "U";

  return (
    <motion.aside
      initial={false}
      animate={{ width: expanded ? 240 : 64 }}
      transition={{ duration: 0.28, ease: [0.16, 1, 0.3, 1] }}
      className="fixed left-0 top-0 h-screen z-50 flex flex-col overflow-hidden border-r"
      style={{
        background: "rgba(6,13,27,0.96)",
        backdropFilter: "blur(24px)",
        WebkitBackdropFilter: "blur(24px)",
        borderColor: "rgba(56,189,248,0.12)",
      }}
      onMouseEnter={() => setExpanded(true)}
      onMouseLeave={() => setExpanded(false)}
    >
      {/* Logo */}
      <div className="flex items-center h-16 px-4 flex-shrink-0 border-b" style={{ borderColor: "rgba(56,189,248,0.1)" }}>
        <AnimatePresence mode="wait" initial={false}>
          {expanded ? (
            <motion.div key="full" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.18 }}>
              <Logo size="small" />
            </motion.div>
          ) : (
            <motion.div key="icon" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.18 }}>
              <Logo size="small" iconOnly />
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Navigation */}
      <nav className="flex-1 overflow-y-auto overflow-x-hidden py-4 space-y-5">
        {NAV_GROUPS.map((group) => {
          const items = group.items.filter(
            (i) => !i.allow || (role && i.allow.includes(role))
          );
          if (!items.length) return null;
          return (
            <div key={group.groupLabel}>
              <AnimatePresence initial={false}>
                {expanded && (
                  <motion.p
                    initial={{ opacity: 0, x: -8 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0 }}
                    transition={{ duration: 0.18 }}
                    className="px-4 mb-1.5 label-caps"
                  >
                    {group.groupLabel}
                  </motion.p>
                )}
              </AnimatePresence>

              <div className="space-y-0.5 px-2">
                {items.map(({ to, label, icon: Icon }) => (
                  <NavLink
                    key={to}
                    to={to}
                    className={({ isActive }) =>
                      `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all relative group ${
                        isActive
                          ? "text-cyan bg-cyan/10"
                          : "text-muted hover:text-ink hover:bg-white/[0.04]"
                      }`
                    }
                  >
                    {({ isActive }) => (
                      <>
                        {isActive && (
                          <motion.div
                            layoutId="nav-active"
                            className="absolute left-0 top-1/2 -translate-y-1/2 w-0.5 h-5 rounded-full bg-cyan"
                          />
                        )}
                        <Icon className="w-4 h-4 flex-shrink-0" strokeWidth={isActive ? 2.5 : 2} />
                        <AnimatePresence initial={false}>
                          {expanded && (
                            <motion.span
                              initial={{ opacity: 0, x: -8, width: 0 }}
                              animate={{ opacity: 1, x: 0, width: "auto" }}
                              exit={{ opacity: 0, width: 0 }}
                              transition={{ duration: 0.18 }}
                              className="truncate overflow-hidden whitespace-nowrap"
                            >
                              {label}
                            </motion.span>
                          )}
                        </AnimatePresence>
                      </>
                    )}
                  </NavLink>
                ))}
              </div>
            </div>
          );
        })}
      </nav>

      {/* Bottom: Profile & Logout */}
      <div className="px-2 py-3 border-t space-y-0.5 flex-shrink-0" style={{ borderColor: "rgba(255,255,255,0.05)" }}>
        <NavLink
          to="/profile"
          className={({ isActive }) =>
            `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all ${
              isActive ? "text-cyan bg-cyan/10" : "text-muted hover:text-ink hover:bg-white/[0.04]"
            }`
          }
        >
          <div className="w-5 h-5 rounded-md bg-gradient-to-br from-cyan/20 to-violet/20 border border-cyan/20 flex items-center justify-center flex-shrink-0">
            <span className="text-[9px] font-bold text-cyan">{initials}</span>
          </div>
          <AnimatePresence initial={false}>
            {expanded && (
              <motion.div
                initial={{ opacity: 0, width: 0 }}
                animate={{ opacity: 1, width: "auto" }}
                exit={{ opacity: 0, width: 0 }}
                transition={{ duration: 0.18 }}
                className="overflow-hidden"
              >
                <p className="text-xs font-semibold text-ink truncate">{fullName || "Account"}</p>
                <p className="text-[9px] font-mono text-muted truncate">{hospitalCode}</p>
              </motion.div>
            )}
          </AnimatePresence>
        </NavLink>

        <button
          onClick={handleLogout}
          className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium w-full text-left text-muted hover:text-critical hover:bg-critical/[0.06] transition-all"
        >
          <LogOut className="w-4 h-4 flex-shrink-0" />
          <AnimatePresence initial={false}>
            {expanded && (
              <motion.span
                initial={{ opacity: 0, width: 0 }}
                animate={{ opacity: 1, width: "auto" }}
                exit={{ opacity: 0, width: 0 }}
                transition={{ duration: 0.18 }}
                className="overflow-hidden whitespace-nowrap"
              >
                Log Out
              </motion.span>
            )}
          </AnimatePresence>
        </button>

        {/* Expand hint */}
        <AnimatePresence initial={false}>
          {!expanded && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="flex justify-center pt-1"
            >
              <ChevronRight className="w-3 h-3 text-subtle" />
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </motion.aside>
  );
}
