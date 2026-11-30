import { apiClient } from "./client";
import type { DashboardMetrics, SafetyRule } from "../types";

export const fetchDashboard = () =>
  apiClient.get<DashboardMetrics>("/api/analytics/dashboard").then((r) => r.data);

export interface AgentStatus {
  agent_type: string;
  online: boolean;
  decisions_total: number;
  last_decision_at: string | null;
  last_confidence: number | null;
}

export const fetchAgentStatus = () =>
  apiClient
    .get<{ agents_active: number; agents_total: number; agents: AgentStatus[] }>("/api/agents/status")
    .then((r) => r.data);

export const fetchAgentActivity = (limit = 20) =>
  apiClient
    .get<any>("/api/agents/activity", { params: { limit } })
    .then((r) => (Array.isArray(r.data) ? r.data : r.data?.results ?? []));

export const fetchSafetyRules = () =>
  apiClient
    .get<any>("/api/safety/rules")
    .then((r) => (Array.isArray(r.data) ? r.data : r.data?.results ?? []));

export interface SafetyEvent {
  id: string;
  patient_id: string | null;
  rule_id: string | null;
  event_type: string;
  reason: string;
}

export const fetchSafetyEvents = (limit = 50) =>
  apiClient
    .get<any>("/api/safety/events", { params: { limit } })
    .then((r) => (Array.isArray(r.data) ? r.data : r.data?.results ?? []));

export const fetchTrustScore = () =>
  apiClient
    .get<{ trust_score: number; total_decisions: number; safety_interventions: number }>(
      "/api/safety/trust-score"
    )
    .then((r) => r.data);

export interface Doctor {
  id: string;
  public_doctor_code: string;
  display_name: string;
  specialty: string;
  availability: string;
  workload: number;
  max_workload: number;
}

export const listDoctors = () =>
  apiClient.get<any>("/api/doctors").then((r) => (Array.isArray(r.data) ? r.data : r.data?.results ?? []));

export interface Bed {
  id: string;
  public_bed_code: string;
  department: string;
  bed_type: string;
  status: string;
}

export const listBeds = () =>
  apiClient.get<any>("/api/beds").then((r) => (Array.isArray(r.data) ? r.data : r.data?.results ?? []));

export interface ResourceItem {
  id: string;
  resource_type: string;
  total_quantity: number;
  available_quantity: number;
  critical_threshold: number;
  status: string;
}

export const listResources = () =>
  apiClient.get<any>("/api/resources").then((r) => (Array.isArray(r.data) ? r.data : r.data?.results ?? []));

export interface Conflict {
  id: string;
  conflict_type: string;
  status: string;
  competing_requests: unknown[];
  resolution: Record<string, unknown> | null;
}

export const listConflicts = () =>
  apiClient.get<any>("/api/conflicts").then((r) => (Array.isArray(r.data) ? r.data : r.data?.results ?? []));

export const optimizeResources = () =>
  apiClient
    .post<{ patients_reassessed: number; newly_admitted: number; still_waiting: number }>(
      "/api/agents/optimize"
    )
    .then((r) => r.data);

export const createSafetyRule = (payload: { name: string; category: string }) =>
  apiClient.post<SafetyRule>("/api/safety/rules", payload).then((r) => r.data);

export const toggleSafetyRule = (id: string, active: boolean) =>
  apiClient.patch<SafetyRule>(`/api/safety/rules/${id}`, { active }).then((r) => r.data);

export interface MessageBusItem {
  id: string;
  created_at: string;
  sender: string;
  receiver: string;
  payload: string;
  patient_code: string | null;
  priority: string | null;
  status: string;
  confidence: number;
}

export const fetchMessageBus = (limit = 20) =>
  apiClient
    .get<{ messages: MessageBusItem[] }>("/api/agents/message-bus", { params: { limit } })
    .then((r) => r.data.messages);

export interface NetworkStatus {
  coordinator: { trust_score: number; resolved_pct: number };
  agents: {
    agent_type: string;
    load_pct: number;
    caption: string;
    decisions_total?: number;
  }[];
}

export const fetchNetworkStatus = () =>
  apiClient.get<NetworkStatus>("/api/agents/network-status").then((r) => r.data);
