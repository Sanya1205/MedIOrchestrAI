import { apiClient } from "./client";

export interface RLPolicySummary {
  episodes_trained: number;
  total_transitions: number;
  states_learned: number;
  reward_history: number[];
  updated_at: string;
}

export const fetchRLPolicy = () => apiClient.get<RLPolicySummary>("/api/rl/policy").then((r) => r.data);

export interface TrainResponse {
  episodes_trained: number;
  total_transitions: number;
  states_learned: number;
  reward_history_this_run: number[];
}

export const trainRLPolicy = (episodes: number, seed?: number) =>
  apiClient.post<TrainResponse>("/api/rl/train", { episodes, seed }).then((r) => r.data);

export interface RLRecommendation {
  state: string;
  state_breakdown: {
    waiting_bucket: number;
    critical_bucket: number;
    icu_bucket: number;
    doctor_bucket: number;
    resource_bucket: number;
  };
  recommended_action: string;
  q_value: number;
  confidence: number;
  all_q_values: Record<string, number> | null;
  applicable: boolean;
  safety_note: string;
}

export const fetchRLRecommendation = () =>
  apiClient.get<RLRecommendation>("/api/rl/recommend").then((r) => r.data);

export interface RLTransitionRow {
  episode: number;
  step: number;
  state: string;
  action: string;
  reward: number;
  next_state: string;
  created_at: string;
}

export const fetchRLTransitions = (limit = 30) =>
  apiClient.get<RLTransitionRow[]>("/api/rl/transitions", { params: { limit } }).then((r) => r.data);
