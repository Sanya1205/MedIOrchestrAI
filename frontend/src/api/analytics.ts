import { apiClient } from "./client";
import type { DashboardMetrics } from "../types";

export const fetchDashboardMetrics = () =>
  apiClient.get<DashboardMetrics>("/api/analytics/dashboard").then((r) => r.data);

export const fetchAgentStatus = () =>
  apiClient
    .get<{
      agents_active: number;
      agents_total: number;
      agents: {
        agent_type: string;
        online: boolean;
        decisions_total: number;
        last_decision_at: string | null;
        last_confidence: number | null;
      }[];
    }>("/api/agents/status")
    .then((r) => r.data);
