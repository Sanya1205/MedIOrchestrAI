import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { Role } from "../types";

interface SessionPayload {
  access_token: string;
  role: Role;
  hospital_id: string;
  hospital_code: string;
  user_id: string;
  full_name: string;
}

interface AuthState {
  accessToken: string | null;
  role: Role | null;
  hospitalId: string | null;
  hospitalCode: string | null;
  userId: string | null;
  fullName: string | null;
  isInitializing: boolean;
  setSession: (payload: SessionPayload) => void;
  clearSession: () => void;
  setInitializing: (v: boolean) => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      accessToken: null,
      role: null,
      hospitalId: null,
      hospitalCode: null,
      userId: null,
      fullName: null,
      isInitializing: false,
      setSession: (payload) =>
        set({
          accessToken: payload.access_token,
          role: payload.role,
          hospitalId: payload.hospital_id,
          hospitalCode: payload.hospital_code,
          userId: payload.user_id,
          fullName: payload.full_name,
          isInitializing: false,
        }),
      clearSession: () =>
        set({
          accessToken: null,
          role: null,
          hospitalId: null,
          hospitalCode: null,
          userId: null,
          fullName: null,
          isInitializing: false,
        }),
      setInitializing: (v) => set({ isInitializing: v }),
    }),
    {
      name: "mediorchestrai-auth",
    }
  )
);
