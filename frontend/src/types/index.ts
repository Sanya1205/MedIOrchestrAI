export type Role =
  | "HOSPITAL_ADMIN"
  | "OPERATIONS_MANAGER"
  | "RESEARCHER"
  | "CLINICAL_REVIEWER"
  | "DATA_MANAGER"
  | "VIEWER";

export interface MeResponse {
  id: string;
  email: string;
  full_name: string;
  role: Role;
  hospital_id: string;
  hospital_code: string;
  hospital_name: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  role: Role;
  hospital_id: string;
  hospital_code: string;
  user_id: string;
  full_name: string;
}

export interface Patient {
  id: string;
  public_patient_code: string;
  age: number | string;
  gender: string;
  department: string;
  arrival_mode: string | null;
  heart_rate: number;
  spo2: number;
  systolic_bp: number;
  diastolic_bp: number;
  temperature: number;
  symptoms: string[];
  emergency_status: boolean;
  severity_score: number | null;
  priority: string | null;
  status: string;
  assigned_bed_id: string | null;
  assigned_doctor_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface AgentDecision {
  id: string;
  patient_id: string;
  agent_type: "TRIAGE" | "BED" | "DOCTOR" | "RESOURCE" | "COORDINATOR";
  proposed_action: Record<string, unknown>;
  reasons: string[];
  confidence: number;
  status: string;
  created_at: string;
}

export interface ConflictOut {
  conflict_type: string;
  status: string;
  resolution: Record<string, unknown>;
}

export interface SafetyEventOut {
  event_type: string;
  reason: string;
  stage: string;
}

export interface PatientAssessmentOut {
  patient: Patient;
  decisions: AgentDecision[];
  conflicts: ConflictOut[];
  safety_events: SafetyEventOut[];
}

export interface DashboardMetrics {
  waiting_patients: number;
  critical_patients: number;
  bed_utilization_pct: number;
  active_conflicts: number;
  agents_active: number;
  agents_total: number;
  avg_waiting_minutes: number;
  capacity_by_department: Record<string, number>;
  recent_activity: {
    agent_type: string;
    created_at: string;
    confidence: number;
    status: string;
    summary: string;
  }[];
}

export interface SafetyRule {
  id: string;
  rule_code: string;
  name: string;
  category: string;
  active: boolean;
  protected: boolean;
  trigger_count: number;
}
