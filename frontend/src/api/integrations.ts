import { apiClient } from "./client";

export type EntityType = "patients" | "doctors" | "beds" | "resources";

export interface UploadResponse {
  entity_type: EntityType;
  columns: string[];
  row_count: number;
  sample_rows: Record<string, unknown>[];
  rows: Record<string, unknown>[];
  suggested_mapping: Record<string, string>;
  target_fields: Record<string, { required: boolean; type: string; default?: unknown }>;
}

export const uploadDataFile = (entityType: EntityType, file: File) => {
  const form = new FormData();
  form.append("entity_type", entityType);
  form.append("file", file);
  return apiClient
    .post<UploadResponse>("/api/integrations/upload", form, {
      headers: { "Content-Type": "multipart/form-data" },
    })
    .then((r) => r.data);
};

export interface ValidateResponse {
  valid_rows: Record<string, unknown>[];
  invalid_rows: { row_index: number; errors: string[]; raw: Record<string, unknown> }[];
  warnings: string[];
  valid_count: number;
  invalid_count: number;
}

export const validateDataRows = (
  entityType: EntityType,
  rows: Record<string, unknown>[],
  mapping: Record<string, string>
) =>
  apiClient
    .post<ValidateResponse>("/api/integrations/validate", { entity_type: entityType, rows, mapping })
    .then((r) => r.data);

export const importDataRows = (entityType: EntityType, rows: Record<string, unknown>[]) =>
  apiClient
    .post<{ entity_type: EntityType; created: number }>("/api/integrations/import", {
      entity_type: entityType,
      rows,
    })
    .then((r) => r.data);
