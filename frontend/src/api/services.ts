import { apiClient } from "./client";

// ── Types ────────────────────────────────────────────────────────────────────
export interface Patient {
  id: string;
  public_patient_code: string;
  age: number | null;
  gender: string;
  department: string;
  heart_rate: number | null;
  spo2: number | null;
  systolic_bp: number | null;
  diastolic_bp: number | null;
  temperature: number | null;
  emergency_status: boolean;
  severity: string;
  priority: string;
  symptoms: string[];
  status: "WAITING" | "TRIAGED" | "ADMITTED" | "DISCHARGED";
  assigned_bed?: string | null;
  assigned_doctor?: string | null;
  created_at: string;
}

export interface Bed {
  id: string;
  public_bed_code: string;
  department: string;
  bed_type: string;
  status: "AVAILABLE" | "OCCUPIED" | "RESERVED" | "CLEANING" | "MAINTENANCE";
  reserved_patient?: string | null;
}

export interface Doctor {
  id: string;
  display_name: string;
  specialty: string;
  department: string;
  workload: number;
  max_workload: number;
  availability: "AVAILABLE" | "BUSY" | "OFF_DUTY";
}

export interface ResourceItem {
  id: string;
  resource_type: string;
  department: string;
  total_quantity: number;
  available_quantity: number;
  reserved_quantity: number;
  critical_threshold: number;
  status: "NOMINAL" | "CRITICAL";
}

export interface AgentInfo {
  id: string;
  name: string;
  role: string;
  status: "RUNNING" | "IDLE" | "WARNING" | "COMPLETED" | "ERROR";
  color: string;
  queue_size: number;
  confidence: number;
  latency_ms: number;
  accuracy: number;
  decisions_count: number;
  last_active: string;
}

export interface AgentActivityItem {
  id: string;
  agent_type: string;
  patient_id?: string | null;
  patient_code?: string | null;
  summary: string;
  confidence: number;
  status: string;
  reasons?: string[];
  timestamp: string;
}

export interface SimulationState {
  status: "IDLE" | "RUNNING" | "PAUSED";
  simulation_time: string;
  simulation_date: string;
  speed: number;
  ticks: number;
  events_processed: number;
  active_patients: number;
  bed_utilization_pct: number;
}

export interface SafetyAlertItem {
  id: string;
  severity: "CRITICAL" | "HIGH" | "WARNING";
  rule_name: string;
  message: string;
  patient_id?: string | null;
  status: "ACTIVE" | "ACKNOWLEDGED";
  timestamp: string;
}

export interface DecisionItem {
  decision_id: string;
  patient_id: string;
  patient_code: string;
  agent_type: string;
  priority: string;
  confidence: number;
  status: string;
  natural_language_summary: string;
  created_at: string;
}

// ── Patient Service ──────────────────────────────────────────────────────────
export const patientService = {
  list: () => apiClient.get<any>("/api/patients/").then((r) => (Array.isArray(r.data) ? r.data : r.data?.results ?? [])),
  get: (id: string) => apiClient.get<Patient>(`/api/patients/${id}/`).then((r) => r.data),
  create: (data: Partial<Patient>) => apiClient.post<Patient>("/api/patients/", data).then((r) => r.data),
  update: (id: string, data: Partial<Patient>) => apiClient.patch<Patient>(`/api/patients/${id}/`, data).then((r) => r.data),
  delete: (id: string) => apiClient.delete(`/api/patients/${id}/`),
  triage: (patient_id: string) => apiClient.post<{ patient_id: string; esi_level: number; severity: string; priority: string; factors: string[] }>("/api/triage/", { patient_id }).then((r) => r.data),
};

// ── Bed Service ──────────────────────────────────────────────────────────────
export const bedService = {
  list: () => apiClient.get<any>("/api/beds/").then((r) => (Array.isArray(r.data) ? r.data : r.data?.results ?? [])),
  get: (id: string) => apiClient.get<Bed>(`/api/beds/${id}/`).then((r) => r.data),
  create: (data: Partial<Bed>) => apiClient.post<Bed>("/api/beds/", data).then((r) => r.data),
  assign: (id: string, patient_id: string) => apiClient.post<{ bed_id: string; patient_id: string; status: string }>(`/api/beds/${id}/assign/`, { patient_id }).then((r) => r.data),
  release: (id: string) => apiClient.post<{ bed_id: string; status: string }>(`/api/beds/${id}/release/`, {}).then((r) => r.data),
};

// ── Doctor Service ───────────────────────────────────────────────────────────
export const doctorService = {
  list: () => apiClient.get<any>("/api/doctors/").then((r) => (Array.isArray(r.data) ? r.data : r.data?.results ?? [])),
  get: (id: string) => apiClient.get<Doctor>(`/api/doctors/${id}/`).then((r) => r.data),
  assign: (id: string, patient_id: string) => apiClient.post<{ doctor_id: string; patient_id: string }>(`/api/doctors/${id}/assign/`, { patient_id }).then((r) => r.data),
};

// ── Resource Service ─────────────────────────────────────────────────────────
export const resourceService = {
  list: () => apiClient.get<any>("/api/resources/").then((r) => (Array.isArray(r.data) ? r.data : r.data?.results ?? [])),
  get: (id: string) => apiClient.get<ResourceItem>(`/api/resources/${id}/`).then((r) => r.data),
  reserve: (id: string, quantity = 1, patient_id?: string, reason?: string) => apiClient.post<ResourceItem>(`/api/resources/${id}/reserve/`, { quantity, patient_id, reason }).then((r) => r.data),
};

// ── Agent Service ────────────────────────────────────────────────────────────
export const agentService = {
  list: () => apiClient.get<AgentInfo[]>("/api/agents/").then((r) => r.data),
  get: (id: string) => apiClient.get<any>(`/api/agents/${id}/`).then((r) => r.data),
  getActivity: (limit = 30) => apiClient.get<AgentActivityItem[]>("/api/agents/activity/", { params: { limit } }).then((r) => r.data),
};

// ── Simulation Service ───────────────────────────────────────────────────────
export const simulationService = {
  getStatus: () => apiClient.get<SimulationState>("/api/simulation/status/").then((r) => r.data),
  start: (speed = 1.0) => apiClient.post<any>("/api/simulation/start/", { speed }).then((r) => r.data),
  pause: () => apiClient.post<any>("/api/simulation/pause/").then((r) => r.data),
  reset: () => apiClient.post<any>("/api/simulation/reset/").then((r) => r.data),
  tick: () => apiClient.post<any>("/api/simulation/tick/").then((r) => r.data),
};

// ── Safety Service ───────────────────────────────────────────────────────────
export const safetyService = {
  listRules: () => apiClient.get<any>("/api/safety/rules/").then((r) => (Array.isArray(r.data) ? r.data : r.data?.results ?? [])),
  toggleRule: (id: string, active: boolean) => apiClient.patch(`/api/safety/rules/${id}/`, { active }).then((r) => r.data),
  listAlerts: () => apiClient.get<SafetyAlertItem[]>("/api/safety/alerts/").then((r) => r.data),
  acknowledgeAlert: (id: string) => apiClient.post(`/api/safety/alerts/${id}/acknowledge/`).then((r) => r.data),
  getTrustScore: () => apiClient.get<{ trust_score: number; total_decisions: number; safety_interventions: number; compliance_rate: string }>("/api/safety/trust-score/").then((r) => r.data),
};

// ── Explainability / XAI Service ─────────────────────────────────────────────
export const xaiService = {
  listDecisions: (limit = 30, agent_type?: string) => apiClient.get<DecisionItem[]>("/api/decisions/", { params: { limit, agent_type } }).then((r) => r.data),
  getDecisionExplanation: (id: string) => apiClient.get<any>(`/api/decisions/${id}/`).then((r) => r.data),
};

// ── Metrics Service ──────────────────────────────────────────────────────────
export const metricsService = {
  getOverview: () => apiClient.get<any>("/api/hospital/overview/").then((r) => r.data),
  getDashboardAnalytics: () => apiClient.get<any>("/api/analytics/dashboard/").then((r) => r.data),
  getGlobalMetrics: () => apiClient.get<any>("/api/metrics/").then((r) => r.data),
};

// ── Dataset Service ──────────────────────────────────────────────────────────
export const datasetService = {
  list: () => apiClient.get<any>("/api/datasets/").then((r) => (Array.isArray(r.data) ? r.data : r.data?.results ?? [])),
  upload: (formData: FormData) => apiClient.post("/api/datasets/upload/", formData).then((r) => r.data),
  getProfile: (id: string) => apiClient.get<any>(`/api/datasets/${id}/profile/`).then((r) => r.data),
  mapColumns: (id: string, mappings: Record<string, string>) => apiClient.post(`/api/datasets/${id}/map/`, { mappings }).then((r) => r.data),
  delete: (id: string) => apiClient.delete(`/api/datasets/${id}/`),
};
