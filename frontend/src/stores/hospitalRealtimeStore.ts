import { create } from "zustand";
import { API_BASE_URL } from "../api/client";
import {
  patientService,
  bedService,
  doctorService,
  resourceService,
  agentService,
  simulationService,
  safetyService,
  metricsService,
  type Patient,
  type Bed,
  type Doctor,
  type ResourceItem,
  type AgentInfo,
  type AgentActivityItem,
  type SimulationState,
  type SafetyAlertItem,
} from "../api/services";

export type ConnectionStatus = "LIVE" | "CONNECTING" | "RECONNECTING" | "OFFLINE";

export interface HospitalRealtimeState {
  // Connection
  connectionStatus: ConnectionStatus;
  isLoading: boolean;
  lastSyncedAt: string | null;

  // Real-time collections
  patients: Patient[];
  beds: Bed[];
  doctors: Doctor[];
  resources: ResourceItem[];
  agents: AgentInfo[];
  activity: AgentActivityItem[];
  safetyAlerts: SafetyAlertItem[];
  simulation: SimulationState;
  overview: {
    active_patients: number;
    critical_cases: number;
    high_cases: number;
    total_beds: number;
    available_beds: number;
    occupied_beds: number;
    icu_available: number;
    total_doctors: number;
    active_doctors: number;
    total_nurses: number;
    resource_capacity_pct: number;
    system_status: string;
  };

  // Actions
  initRealtime: (token: string) => () => void;
  syncFromRest: () => Promise<void>;
  disconnect: () => void;

  // UI Mutation helpers
  addPatient: (data: Partial<Patient>) => Promise<Patient>;
  updatePatient: (id: string, data: Partial<Patient>) => Promise<Patient>;
  deletePatient: (id: string) => Promise<void>;
  runTriage: (patientId: string) => Promise<void>;
  assignBed: (bedId: string, patientId: string) => Promise<void>;
  releaseBed: (bedId: string) => Promise<void>;
  reserveResource: (resourceId: string, quantity?: number, patientId?: string) => Promise<void>;
  startSimulation: (speed?: number) => Promise<void>;
  pauseSimulation: () => Promise<void>;
  resetSimulation: () => Promise<void>;
  stepSimulationTick: () => Promise<void>;
  toggleSimulationStream: () => Promise<void>;
  acknowledgeAlert: (alertId: string) => Promise<void>;
}

let socketInstance: WebSocket | null = null;
let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
let autoTickTimer: ReturnType<typeof setInterval> | null = null;
let reconnectAttempts = 0;
let isIntentionallyClosed = false;

let fallbackPollTimer: ReturnType<typeof setInterval> | null = null;

const startFallbackPolling = () => {
  if (fallbackPollTimer) return;
  fallbackPollTimer = setInterval(() => {
    if (typeof document !== "undefined" && !document.hidden) {
      useHospitalRealtimeStore.getState().syncFromRest();
    }
  }, 4000);
};

const stopFallbackPolling = () => {
  if (fallbackPollTimer) {
    clearInterval(fallbackPollTimer);
    fallbackPollTimer = null;
  }
};

const startAutoTicker = () => {
  if (autoTickTimer) clearInterval(autoTickTimer);
  autoTickTimer = setInterval(async () => {
    try {
      await simulationService.tick();
    } catch {
      // Ignore network glitch on background auto tick
    }
  }, 2500);
};

const stopAutoTicker = () => {
  if (autoTickTimer) {
    clearInterval(autoTickTimer);
    autoTickTimer = null;
  }
};

export const useHospitalRealtimeStore = create<HospitalRealtimeState>((set, get) => ({
  connectionStatus: "OFFLINE",
  isLoading: false,
  lastSyncedAt: null,

  patients: [],
  beds: [],
  doctors: [],
  resources: [],
  agents: [],
  activity: [],
  safetyAlerts: [],
  simulation: {
    status: "IDLE",
    simulation_time: "08:00:00",
    simulation_date: "2026-08-29",
    speed: 1.0,
    ticks: 0,
    events_processed: 0,
    active_patients: 0,
    bed_utilization_pct: 0,
  },
  overview: {
    active_patients: 0,
    critical_cases: 0,
    high_cases: 0,
    total_beds: 0,
    available_beds: 0,
    occupied_beds: 0,
    icu_available: 0,
    total_doctors: 0,
    active_doctors: 0,
    total_nurses: 0,
    resource_capacity_pct: 100,
    system_status: "OPERATIONAL",
  },

  syncFromRest: async () => {
    set({ isLoading: true });
    try {
      const [
        patientsRes,
        bedsRes,
        doctorsRes,
        resourcesRes,
        agentsRes,
        activityRes,
        simRes,
        alertsRes,
        overviewRes,
      ] = await Promise.allSettled([
        patientService.list(),
        bedService.list(),
        doctorService.list(),
        resourceService.list(),
        agentService.list(),
        agentService.getActivity(30),
        simulationService.getStatus(),
        safetyService.listAlerts(),
        metricsService.getOverview(),
      ]);

      const simState = simRes.status === "fulfilled" ? simRes.value : get().simulation;
      if (simState.status === "RUNNING") {
        startAutoTicker();
      }

      set({
        patients: patientsRes.status === "fulfilled" ? patientsRes.value : get().patients,
        beds: bedsRes.status === "fulfilled" ? bedsRes.value : get().beds,
        doctors: doctorsRes.status === "fulfilled" ? doctorsRes.value : get().doctors,
        resources: resourcesRes.status === "fulfilled" ? resourcesRes.value : get().resources,
        agents: agentsRes.status === "fulfilled" ? agentsRes.value : get().agents,
        activity: activityRes.status === "fulfilled" ? activityRes.value : get().activity,
        simulation: simState,
        safetyAlerts: alertsRes.status === "fulfilled" ? alertsRes.value : get().safetyAlerts,
        overview: overviewRes.status === "fulfilled" ? overviewRes.value : get().overview,
        lastSyncedAt: new Date().toISOString(),
        isLoading: false,
      });
    } catch {
      set({ isLoading: false });
    }
  },

  initRealtime: (token: string) => {
    if (!token) return () => {};

    isIntentionallyClosed = false;
    get().syncFromRest();

    const connectWebSocket = () => {
      if (socketInstance && (socketInstance.readyState === WebSocket.OPEN || socketInstance.readyState === WebSocket.CONNECTING)) {
        return;
      }

      set({ connectionStatus: reconnectAttempts > 0 ? "RECONNECTING" : "CONNECTING" });

      const wsBase = API_BASE_URL.replace(/^http/, "ws");
      const wsUrl = `${wsBase}/ws/hospital/?token=${encodeURIComponent(token)}`;

      try {
        socketInstance = new WebSocket(wsUrl);

        socketInstance.onopen = () => {
          stopFallbackPolling();
          set({ connectionStatus: "LIVE" });
          reconnectAttempts = 0;
        };

        socketInstance.onclose = () => {
          startFallbackPolling();
          if (!isIntentionallyClosed) {
            set({ connectionStatus: "RECONNECTING" });
            const delay = Math.min(10000, 1000 * Math.pow(1.5, reconnectAttempts));
            reconnectAttempts++;
            if (reconnectTimer) clearTimeout(reconnectTimer);
            reconnectTimer = setTimeout(connectWebSocket, delay);
          } else {
            set({ connectionStatus: "OFFLINE" });
          }
        };

        socketInstance.onerror = () => {
          startFallbackPolling();
          socketInstance?.close();
        };

        socketInstance.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data);
            const type = data.type || data.event_type;
            const payload = data.payload || {};

            // ── Real-time Dispatcher ──
            switch (type) {
              case "PATIENT_CREATED": {
                set((state) => ({
                  patients: [payload, ...state.patients.filter((p) => p.id !== payload.id)],
                  overview: { ...state.overview, active_patients: state.overview.active_patients + 1 },
                }));
                break;
              }

              case "PATIENT_UPDATED": {
                set((state) => ({
                  patients: state.patients.map((p) => (p.id === payload.id ? { ...p, ...payload } : p)),
                }));
                break;
              }

              case "PATIENT_VITALS_UPDATED": {
                set((state) => ({
                  patients: state.patients.map((p) =>
                    p.id === payload.patient_id || p.public_patient_code === payload.patient_code
                      ? {
                          ...p,
                          heart_rate: payload.heart_rate ?? p.heart_rate,
                          spo2: payload.spo2 ?? p.spo2,
                          systolic_bp: payload.systolic_bp ?? p.systolic_bp,
                        }
                      : p
                  ),
                }));
                break;
              }

              case "PATIENT_DELETED": {
                set((state) => ({
                  patients: state.patients.filter((p) => p.id !== payload.patient_id),
                }));
                break;
              }

              case "TRIAGE_COMPLETED": {
                set((state) => ({
                  patients: state.patients.map((p) =>
                    p.id === payload.patient_id || p.public_patient_code === payload.patient_code
                      ? {
                          ...p,
                          status: "TRIAGED",
                          severity: payload.severity || p.severity,
                          priority: payload.priority || p.priority,
                        }
                      : p
                  ),
                }));
                break;
              }

              case "BED_ASSIGNED": {
                set((state) => ({
                  beds: state.beds.map((b) =>
                    b.id === payload.bed_id || b.public_bed_code === payload.bed_code
                      ? { ...b, status: "OCCUPIED", reserved_patient: payload.patient_id }
                      : b
                  ),
                  patients: state.patients.map((p) =>
                    p.id === payload.patient_id || p.public_patient_code === payload.patient_code
                      ? { ...p, status: "ADMITTED", assigned_bed: payload.bed_id }
                      : p
                  ),
                  overview: {
                    ...state.overview,
                    available_beds: Math.max(0, state.overview.available_beds - 1),
                    occupied_beds: state.overview.occupied_beds + 1,
                  },
                }));
                break;
              }

              case "BED_RELEASED": {
                set((state) => ({
                  beds: state.beds.map((b) =>
                    b.id === payload.bed_id || b.public_bed_code === payload.bed_code
                      ? { ...b, status: "AVAILABLE", reserved_patient: null }
                      : b
                  ),
                  overview: {
                    ...state.overview,
                    available_beds: state.overview.available_beds + 1,
                    occupied_beds: Math.max(0, state.overview.occupied_beds - 1),
                  },
                }));
                break;
              }

              case "BED_UPDATED": {
                set((state) => ({
                  beds: state.beds.map((b) => (b.id === payload.id ? { ...b, ...payload } : b)),
                }));
                break;
              }

              case "DOCTOR_ASSIGNED": {
                set((state) => ({
                  doctors: state.doctors.map((d) =>
                    d.id === payload.doctor_id
                      ? { ...d, workload: payload.workload || d.workload + 1 }
                      : d
                  ),
                }));
                break;
              }

              case "DOCTOR_STATUS_CHANGED": {
                set((state) => ({
                  doctors: state.doctors.map((d) => (d.id === payload.id ? { ...d, ...payload } : d)),
                }));
                break;
              }

              case "RESOURCE_RESERVED":
              case "RESOURCE_UPDATED": {
                set((state) => ({
                  resources: state.resources.map((r) =>
                    r.id === payload.id || r.resource_type === payload.resource_type
                      ? { ...r, ...payload }
                      : r
                  ),
                }));
                break;
              }

              case "AGENT_DECISION": {
                const activityItem: AgentActivityItem = {
                  id: `decision-${Date.now()}-${Math.random()}`,
                  agent_type: payload.agent_type || "COORDINATOR",
                  patient_id: payload.patient_id,
                  patient_code: payload.patient_code,
                  summary: payload.summary || "Agent decision registered",
                  confidence: payload.confidence || 0.95,
                  status: "APPROVED",
                  reasons: payload.factors || [],
                  timestamp: data.timestamp || new Date().toISOString(),
                };
                set((state) => ({
                  activity: [activityItem, ...state.activity].slice(0, 40),
                }));
                break;
              }

              case "SIMULATION_STARTED": {
                startAutoTicker();
                set((state) => ({
                  simulation: { ...state.simulation, ...payload, status: "RUNNING" },
                }));
                break;
              }

              case "SIMULATION_PAUSED": {
                stopAutoTicker();
                set((state) => ({
                  simulation: { ...state.simulation, ...payload, status: "PAUSED" },
                }));
                break;
              }

              case "SIMULATION_RESET": {
                stopAutoTicker();
                set((state) => ({
                  simulation: { ...state.simulation, ...payload, status: "IDLE" },
                }));
                break;
              }

              case "SIMULATION_TICK": {
                set((state) => ({
                  simulation: {
                    ...state.simulation,
                    simulation_time: payload.simulation_time || state.simulation.simulation_time,
                    ticks: payload.tick || state.simulation.ticks + 1,
                  },
                }));
                break;
              }

              case "SAFETY_ALERT": {
                set((state) => ({
                  safetyAlerts: [payload, ...state.safetyAlerts].slice(0, 30),
                }));
                break;
              }

              case "SAFETY_ALERT_ACKNOWLEDGED": {
                set((state) => ({
                  safetyAlerts: state.safetyAlerts.map((a) =>
                    a.id === payload.alert_id ? { ...a, status: "ACKNOWLEDGED" } : a
                  ),
                }));
                break;
              }

              case "SYSTEM_STATUS_CHANGED": {
                set({ connectionStatus: "LIVE" });
                break;
              }
            }
          } catch {
            // Malformed frame ignored
          }
        };
      } catch {
        set({ connectionStatus: "OFFLINE" });
      }
    };

    connectWebSocket();

    return () => {
      isIntentionallyClosed = true;
      stopAutoTicker();
      stopFallbackPolling();
      if (reconnectTimer) clearTimeout(reconnectTimer);
      if (socketInstance) {
        socketInstance.close();
        socketInstance = null;
      }
      set({ connectionStatus: "OFFLINE" });
    };
  },

  disconnect: () => {
    isIntentionallyClosed = true;
    stopAutoTicker();
    stopFallbackPolling();
    if (reconnectTimer) clearTimeout(reconnectTimer);
    if (socketInstance) {
      socketInstance.close();
      socketInstance = null;
    }
    set({ connectionStatus: "OFFLINE" });
  },

  // ── UI Mutation Actions ──
  addPatient: async (data) => {
    const res = await patientService.create(data);
    return res;
  },

  updatePatient: async (id, data) => {
    const res = await patientService.update(id, data);
    return res;
  },

  deletePatient: async (id) => {
    await patientService.delete(id);
  },

  runTriage: async (patientId) => {
    await patientService.triage(patientId);
  },

  assignBed: async (bedId, patientId) => {
    await bedService.assign(bedId, patientId);
  },

  releaseBed: async (bedId) => {
    await bedService.release(bedId);
  },

  reserveResource: async (resourceId, quantity = 1, patientId) => {
    await resourceService.reserve(resourceId, quantity, patientId);
  },

  startSimulation: async (speed = 1.0) => {
    startAutoTicker();
    await simulationService.start(speed);
  },

  pauseSimulation: async () => {
    stopAutoTicker();
    await simulationService.pause();
  },

  resetSimulation: async () => {
    stopAutoTicker();
    await simulationService.reset();
  },

  stepSimulationTick: async () => {
    await simulationService.tick();
  },

  toggleSimulationStream: async () => {
    const current = get().simulation.status;
    if (current === "RUNNING") {
      get().pauseSimulation();
    } else {
      get().startSimulation(1.0);
    }
  },

  acknowledgeAlert: async (alertId) => {
    await safetyService.acknowledgeAlert(alertId);
  },
}));
