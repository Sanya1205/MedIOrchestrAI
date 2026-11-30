import { apiClient } from "./client";
import type { TokenResponse, MeResponse } from "../types";

export interface RegisterHospitalPayload {
  admin_full_name: string;
  admin_email: string;
  admin_password: string;
  hospital_name: string;
  hospital_type?: string;
  registration_number?: string;
  city?: string;
  timezone?: string;
  total_beds?: number;
  icu_beds?: number;
  emergency_beds?: number;
}

export interface JoinHospitalPayload {
  full_name: string;
  email: string;
  password: string;
  hospital_code: string;
  requested_role?: string;
}

export interface LoginPayload {
  email: string;
  password: string;
  hospital_code: string;
}

export const registerHospital = (payload: RegisterHospitalPayload) =>
  apiClient.post<TokenResponse>("/api/auth/register-hospital", payload).then((r) => r.data);

export const joinHospital = (payload: JoinHospitalPayload) =>
  apiClient.post<TokenResponse>("/api/auth/join-hospital", payload).then((r) => r.data);

export const login = (payload: LoginPayload) =>
  apiClient.post<TokenResponse>("/api/auth/login", payload).then((r) => r.data);

export const logout = () => apiClient.post("/api/auth/logout").then((r) => r.data);

export const fetchMe = () => apiClient.get<MeResponse>("/api/auth/me").then((r) => r.data);

export const forgotPassword = (payload: { email: string; hospital_code: string }) =>
  apiClient
    .post<{ status: string; dev_reset_token?: string; dev_note?: string }>(
      "/api/auth/forgot-password",
      payload
    )
    .then((r) => r.data);

export const resetPassword = (payload: { reset_token: string; new_password: string }) =>
  apiClient.post<{ status: string }>("/api/auth/reset-password", payload).then((r) => r.data);
