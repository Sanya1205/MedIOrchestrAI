import { apiClient } from "./client";

export interface Scenario {
  id: string;
  code: string;
  name: string;
  description: string;
  configuration: Record<string, unknown>;
}

export interface Experiment {
  id: string;
  name: string;
  method: "RULE_BASED" | "INDEPENDENT_AGENTS" | "PROPOSED_MULTI_AGENT";
  random_seed: number;
  status: string;
  dataset?: string;
  scenario?: string;
  result?: {
    average_waiting_time: string;
    bed_utilization: string;
    resource_utilization: string;
    emergency_response_accuracy: string;
    conflict_resolution_rate: string;
    staff_utilization: string;
    safety_violation_rate: string;
    average_rl_reward: string;
    patient_throughput: string;
  };
  created_at: string;
}

export const experimentsApi = {
  getScenarios: async (): Promise<Scenario[]> => {
    const res = await apiClient.get("/api/scenarios/");
    return res.data.results ?? res.data;
  },

  listExperiments: async (): Promise<Experiment[]> => {
    const res = await apiClient.get("/api/experiments/");
    return res.data.results ?? res.data;
  },

  createExperiment: async (data: {
    name: string;
    method: string;
    dataset_id?: string;
    scenario_id?: string;
    random_seed?: number;
  }): Promise<Experiment> => {
    const res = await apiClient.post("/api/experiments/", {
      name: data.name,
      method: data.method,
      dataset: data.dataset_id,
      scenario: data.scenario_id,
      random_seed: data.random_seed ?? 42,
    });
    return res.data;
  },

  runExperiment: async (id: string) => {
    const res = await apiClient.post(`/api/experiments/${id}/run`);
    return res.data;
  },

  optimizePatientPipeline: async (patientId: string) => {
    const res = await apiClient.post("/api/agents/optimize", { patient_id: patientId });
    return res.data;
  },
};
