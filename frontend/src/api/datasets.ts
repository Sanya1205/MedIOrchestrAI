import { apiClient } from "./client";

export interface ProblemStatistic {
  problem: string;
  unique_patient_count: number;
  record_count: number;
  percentage: number;
}

export interface DetectedColumns {
  patient_id: string | null;
  problem: string | null;
  age: string | null;
  gender: string | null;
  severity: string | null;
  date: string | null;
}

export interface DatasetAnalysis {
  total_records: number;
  unique_patients: number | null;
  total_columns: number;
  unique_problems: number | null;
  missing_values: number;
  missing_percentage: number;
  duplicate_records: number;
  data_quality_pct: number;
  detected_columns: DetectedColumns;
  problem_distribution: ProblemStatistic[];
}

export interface Dataset {
  id: string;
  name: string;
  description: string;
  source_type: string;
  file_name: string;
  file_format: string;
  file_size: number;
  row_count: number;
  column_count: number;
  total_records?: number;
  unique_patients?: number | null;
  unique_problems?: number | null;
  total_columns?: number;
  missing_values?: number;
  duplicate_records?: number;
  quality_score: number;
  dataset_hash: string;
  date_range_start: string | null;
  date_range_end: string | null;
  privacy_classification: string;
  detected_columns?: DetectedColumns;
  analysis_summary?: DatasetAnalysis;
  raw_data?: any[];
  mapping_configuration: Record<string, unknown>;
  preprocessing_configuration: Record<string, unknown>;
  dataset_version: number;
  status: string;
  created_at: string;
}

export interface ColumnMapping {
  source_column: string;
  normalized_field: string;
  data_type: string;
  confidence: number;
  mapping_method: string;
  approved: boolean;
}

export interface CapabilityDetail {
  status: "FULLY_SUPPORTED" | "PARTIALLY_SUPPORTED" | "UNAVAILABLE";
  reason: string;
}

export interface CapabilityReport {
  capabilities: {
    triage: CapabilityDetail;
    bed_allocation: CapabilityDetail;
    doctor_scheduling: CapabilityDetail;
    resource_management: CapabilityDetail;
    coordinator: CapabilityDetail;
    rl_simulation: CapabilityDetail;
    explainability: CapabilityDetail;
  };
  active_agents_count: number;
  total_mapped_fields: number;
}

export interface DatasetUploadResponse {
  success: boolean;
  dataset_id: string;
  filename: string;
  dataset: Dataset;
  analysis: DatasetAnalysis;
  profile: any;
  privacy: any;
  mappings: ColumnMapping[];
  quality: any;
  capabilities: any;
}

export const datasetsApi = {
  list: async (): Promise<Dataset[]> => {
    const res = await apiClient.get("/api/datasets/");
    return res.data.results ?? res.data;
  },

  upload: async (file: File, sourceType: string = "CUSTOM", name?: string, description?: string): Promise<DatasetUploadResponse> => {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("source_type", sourceType);
    if (name) formData.append("name", name);
    if (description) formData.append("description", description);

    const res = await apiClient.post<DatasetUploadResponse>("/api/datasets/upload/", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return res.data;
  },

  getProfile: async (id: string) => {
    const res = await apiClient.get(`/api/datasets/${id}/profile/`);
    return res.data;
  },

  getMappings: async (id: string) => {
    const res = await apiClient.get(`/api/datasets/${id}/mapping/`);
    return res.data;
  },

  updateMappings: async (id: string, mappings: ColumnMapping[]) => {
    const res = await apiClient.post(`/api/datasets/${id}/mapping/`, { mappings });
    return res.data;
  },

  getCapabilities: async (id: string): Promise<{ capabilities: CapabilityReport }> => {
    const res = await apiClient.get(`/api/datasets/${id}/capabilities/`);
    return res.data;
  },

  getPreview: async (id: string) => {
    const res = await apiClient.get(`/api/datasets/${id}/preview/`);
    return res.data;
  },

  delete: async (id: string) => {
    const res = await apiClient.delete(`/api/datasets/${id}/`);
    return res.data;
  },
};
