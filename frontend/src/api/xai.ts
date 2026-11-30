import { apiClient } from "./client";

export interface XAIDecisionListItem {
  decision_id: string;
  patient_id: string;
  patient_code: string;
  agent_type: string;
  priority: string | null;
  confidence: number;
  status: string;
  natural_language_summary: string;
  created_at: string;
}

export interface FeatureContribution {
  factor: string;
  contribution: number;
  direction: string;
}

export interface SafetyTouchpoint {
  event_type: string;
  reason: string;
  rule_code: string | null;
}

export interface XAIDecisionDetail {
  decision_id: string;
  patient_id: string;
  patient_code: string;
  agent_type: string;
  proposed_action: Record<string, unknown>;
  reasons: string[];
  confidence: number;
  status: string;
  created_at: string;

  method: string;
  feature_contributions: FeatureContribution[];
  natural_language_summary: string;
  model_version: string;

  safety_touchpoints: SafetyTouchpoint[];
  coordinator_decision: XAIDecisionListItem | null;
}

export const fetchXaiDecisions = (limit = 30, agentType?: string) =>
  apiClient
    .get<any>("/api/xai/decisions", {
      params: { limit, ...(agentType ? { agent_type: agentType } : {}) },
    })
    .then((r) => (Array.isArray(r.data) ? r.data : r.data?.results ?? []));

export const fetchXaiDecisionDetail = (decisionId: string) =>
  apiClient.get<XAIDecisionDetail>(`/api/xai/decisions/${decisionId}`).then((r) => r.data);
