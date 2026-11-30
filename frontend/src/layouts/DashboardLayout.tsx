import { Outlet, useLocation } from "react-router-dom";
import { useEffect } from "react";
import Sidebar from "../components/Sidebar";
import TopBar from "../components/TopBar";
import { LiveActivityContext } from "../hooks/liveActivityContext";
import { useAuthStore } from "../stores/authStore";
import { useHospitalRealtimeStore } from "../stores/hospitalRealtimeStore";

const TITLES: Record<string, string> = {
  "/dashboard": "AI Command Center",
  "/patients": "Patient Intake",
  "/multi-agent-center": "Multi-Agent Center",
  "/safety": "Safety & Trust",
  "/xai": "Explainability Center",
  "/rl-engine": "RL Engine",
  "/data-integration": "Data Integration",
  "/profile": "Profile",
};

export default function DashboardLayout() {
  const location = useLocation();
  const accessToken = useAuthStore((s) => s.accessToken);

  const initRealtime = useHospitalRealtimeStore((s) => s.initRealtime);
  const connectionStatus = useHospitalRealtimeStore((s) => s.connectionStatus);
  const activity = useHospitalRealtimeStore((s) => s.activity);

  // Establish single persistent real-time connection across the dashboard
  useEffect(() => {
    if (!accessToken) return;
    const cleanup = initRealtime(accessToken);
    return cleanup;
  }, [accessToken, initRealtime]);

  const path = "/" + (location.pathname.split("/")[1] || "dashboard");
  const title = TITLES[path] || "MediOrchestrAI";

  return (
    <LiveActivityContext.Provider value={activity as any}>
      <div className="min-h-screen" style={{ background: "#080D1A" }}>
        <Sidebar />
        <TopBar
          title={title}
          wsConnected={connectionStatus === "LIVE"}
          wsStatus={connectionStatus}
        />
        <main
          style={{ marginLeft: "64px", paddingTop: "60px", minHeight: "100vh" }}
        >
          <div className="p-6 lg:p-8">
            <Outlet />
          </div>
        </main>
      </div>
    </LiveActivityContext.Provider>
  );
}
