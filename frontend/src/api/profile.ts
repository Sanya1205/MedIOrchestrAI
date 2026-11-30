import { apiClient } from "./client";
import type { Patient } from "../types";

export interface ProfileOut {
  id: string;
  email: string;
  full_name: string;
  phone: string;
  job_title: string;
  department: string;
  role: string;
  hospital_id: string;
  hospital_name: string;
  hospital_code: string;
  status: string;
}

export interface ProfilePatch {
  full_name?: string;
  phone?: string;
  job_title?: string;
  department?: string;
}

export interface HospitalDetails {
  hospital: {
    id: string;
    public_hospital_code: string;
    name: string;
    hospital_type: string;
    registration_number: string;
    city: string;
    timezone: string;
    total_beds: number;
    icu_beds: number;
    emergency_beds: number;
    status: string;
  };
  operational_summary: {
    active_patients: number;
    critical_patients: number;
    occupied_beds: number;
    available_beds: number;
    total_beds: number;
    icu_utilization_pct: number;
    available_doctors: number;
    total_doctors: number;
    resource_alerts: number;
  };
}

export const fetchProfile = () => apiClient.get<ProfileOut>("/api/profile").then((r) => r.data);

export const updateProfile = (payload: ProfilePatch) =>
  apiClient.patch<ProfileOut>("/api/profile", payload).then((r) => r.data);

export const fetchProfileHospital = () =>
  apiClient.get<HospitalDetails>("/api/profile/hospital").then((r) => r.data);

export const fetchProfilePatients = () =>
  apiClient.get<Patient[]>("/api/profile/patients").then((r) => r.data);
