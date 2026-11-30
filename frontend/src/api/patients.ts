import { apiClient } from "./client";
import type { Patient, PatientAssessmentOut } from "../types";

export interface PatientCreatePayload {
  age: number;
  gender: string;
  arrival_mode?: string;
  department?: string;
  heart_rate?: number;
  spo2?: number;
  systolic_bp?: number;
  diastolic_bp?: number;
  temperature?: number;
  symptoms?: string[];
  emergency_status?: boolean;
}

export const listPatients = (statusFilter?: string) =>
  apiClient
    .get<any>("/api/patients", { params: statusFilter ? { status_filter: statusFilter } : {} })
    .then((r) => (Array.isArray(r.data) ? r.data : r.data?.results ?? []));

export const getPatient = (id: string) =>
  apiClient.get<Patient>(`/api/patients/${id}`).then((r) => r.data);

export const createPatient = (payload: PatientCreatePayload) =>
  apiClient.post<Patient>("/api/patients", payload).then((r) => r.data);

export const assessPatient = (id: string) =>
  apiClient.post<PatientAssessmentOut>(`/api/patients/${id}/assess`).then((r) => r.data);
