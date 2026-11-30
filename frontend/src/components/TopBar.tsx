import { useState, useRef, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Bell, Search, ShieldAlert, Swords, X } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { useLiveActivity } from "../hooks/liveActivityContext";
import { useAuthStore } from "../stores/authStore";

const NOTIFIABLE = new Set(["SAFETY_EVENT", "CONFLICT_DETECTED"]);

function useClickOutside(cb: () => void) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const h = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) cb();
    };
    document.addEventListener("mousedown", h);
    return () => document.removeEventListener("mousedown", h);
  }, [cb]);
  return ref;
}

export default function TopBar({
  title,
  wsConnected,
  wsStatus = "LIVE",
}: {
  title: string;
  wsConnected?: boolean;
  wsStatus?: "LIVE" | "CONNECTING" | "RECONNECTING" | "OFFLINE";
}) {
  const navigate = useNavigate();
  const fullName = useAuthStore((s) => s.fullName);
  const hospitalCode = useAuthStore((s) => s.hospitalCode);
  const activity = useLiveActivity();
  const notifs = activity.filter((a) => NOTIFIABLE.has(a.event_type)).slice(0, 10);

  const [notifOpen, setNotifOpen] = useState(false);
  const [seenCount, setSeenCount] = useState(0);
  const unread = Math.max(0, notifs.length - seenCount);

  const notifRef = useClickOutside(() => setNotifOpen(false));

  const now = new Date();
  const timeStr = now.toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit" });
  const dateStr = now.toLocaleDateString("en-US", { month: "short", day: "numeric" });

  const statusColor =
    wsStatus === "LIVE" || wsConnected
      ? "#10B981"
      : wsStatus === "CONNECTING" || wsStatus === "RECONNECTING"
      ? "#F59E0B"
      : "#EF4444";

  return (
    <header
      className="fixed top-0 right-0 z-40 flex items-center"
      style={{
        left: "64px",
        height: "60px",
        background: "rgba(3,7,18,0.85)",
        backdropFilter: "blur(20px)",
        WebkitBackdropFilter: "blur(20px)",
        borderBottom: "1px solid rgba(56,189,248,0.12)",
      }}
    >
      <div className="flex items-center justify-between w-full px-6">
        {/* Page title & Live Real-Time status indicator */}
        <div className="flex items-center gap-3">
          <div
            className="flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-bold font-mono tracking-wider"
            style={{
              background: `${statusColor}15`,
              border: `1px solid ${statusColor}40`,
              color: statusColor,
            }}
          >
            <span
              className="w-1.5 h-1.5 rounded-full animate-pulse"
              style={{ background: statusColor, boxShadow: `0 0 6px ${statusColor}` }}
            />
            <span>{wsStatus}</span>
          </div>
          <h1 className="font-display text-sm font-bold text-white tracking-tight">{title}</h1>
        </div>

        <div className="flex items-center gap-2">
          {/* Time/date */}
          <div className="hidden lg:flex items-center gap-2 mr-4">
            <span className="font-mono text-xs text-muted">{timeStr}</span>
            <span className="text-subtle text-xs">·</span>
            <span className="font-mono text-xs text-subtle">{dateStr}</span>
          </div>

          {/* Search */}
          <button
            onClick={() => navigate("/patients")}
            className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-lg text-muted hover:text-ink text-xs transition-colors"
            style={{ background: "rgba(255,255,255,0.04)", border: "1px solid rgba(255,255,255,0.07)" }}
          >
            <Search className="w-3.5 h-3.5" />
            <span className="hidden lg:inline">Search patients…</span>
          </button>

          {/* Divider */}
          <div className="w-px h-5 mx-1" style={{ background: "rgba(255,255,255,0.07)" }} />

          {/* Notifications */}
          <div className="relative" ref={notifRef}>
            <button
              onClick={() => {
                setNotifOpen((v) => !v);
                if (!notifOpen) setSeenCount(notifs.length);
              }}
              className="relative w-8 h-8 rounded-lg flex items-center justify-center text-muted hover:text-ink transition-colors"
              style={{ background: "rgba(255,255,255,0.04)" }}
            >
              <Bell className="w-4 h-4" />
              {unread > 0 && (
                <span className="absolute top-1 right-1 w-3.5 h-3.5 rounded-full bg-critical text-[8px] font-bold flex items-center justify-center text-white">
                  {unread > 9 ? "9+" : unread}
                </span>
              )}
            </button>

            <AnimatePresence>
              {notifOpen && (
                <motion.div
                  initial={{ opacity: 0, y: 6, scale: 0.96 }}
                  animate={{ opacity: 1, y: 0, scale: 1 }}
                  exit={{ opacity: 0, y: 4, scale: 0.97 }}
                  transition={{ duration: 0.18 }}
                  className="absolute right-0 mt-2 w-80 rounded-2xl overflow-hidden z-50"
                  style={{
                    background: "rgba(17,22,29,0.98)",
                    backdropFilter: "blur(24px)",
                    border: "1px solid rgba(255,255,255,0.08)",
                    boxShadow: "0 20px 60px rgba(0,0,0,0.6)",
                  }}
                >
                  <div
                    className="flex items-center justify-between px-4 py-3"
                    style={{ borderBottom: "1px solid rgba(255,255,255,0.06)" }}
                  >
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-bold text-ink">Alerts</span>
                      {unread > 0 && <span className="badge badge-cyan">{unread} new</span>}
                    </div>
                    <button onClick={() => setNotifOpen(false)} className="text-muted hover:text-ink">
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </div>

                  <div className="max-h-72 overflow-y-auto">
                    {notifs.length === 0 ? (
                      <div className="px-4 py-8 text-center text-sm text-muted">
                        All systems nominal.
                      </div>
                    ) : (
                      notifs.map((n) => (
                        <div
                          key={n.id}
                          className="px-4 py-3 hover:bg-white/[0.03] transition-colors"
                          style={{ borderBottom: "1px solid rgba(255,255,255,0.04)" }}
                        >
                          <div className="flex items-center gap-2 mb-0.5">
                            {n.event_type === "SAFETY_EVENT" ? (
                              <ShieldAlert className="w-3.5 h-3.5 text-critical" />
                            ) : (
                              <Swords className="w-3.5 h-3.5 text-violet-soft" />
                            )}
                            <span className="label-caps">{n.event_type.replace(/_/g, " ")}</span>
                          </div>
                          <p className="text-xs text-secondary leading-snug">
                            {String(
                              (n.payload as Record<string, unknown>).reason ??
                                (n.payload as Record<string, unknown>).conflict_type ??
                                "New event"
                            )}
                          </p>
                          <p className="text-[10px] text-muted mt-0.5">
                            {new Date(n.at).toLocaleTimeString()}
                          </p>
                        </div>
                      ))
                    )}
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          {/* User chip */}
          <button
            onClick={() => navigate("/profile")}
            className="flex items-center gap-2 pl-1.5 pr-3 py-1.5 rounded-lg hover:bg-white/[0.05] transition-colors"
          >
            <div
              className="w-6 h-6 rounded-md flex items-center justify-center text-[9px] font-bold text-cyan flex-shrink-0"
              style={{ background: "rgba(34,211,238,0.12)", border: "1px solid rgba(34,211,238,0.2)" }}
            >
              {fullName?.split(" ").map((p) => p[0]).slice(0, 2).join("") || "U"}
            </div>
            <div className="hidden md:block text-left">
              <p className="text-xs font-semibold text-ink leading-tight">{fullName || "Account"}</p>
              <p className="text-[9px] font-mono text-muted leading-tight">{hospitalCode}</p>
            </div>
          </button>
        </div>
      </div>
    </header>
  );
}
