// MediOrchestrAI — Centralized Design Tokens
export const colors = {
  bg: {
    primary: "#05070A",
    secondary: "#080B10",
    tertiary: "#0D1117",
  },
  surface: {
    1: "#11161D",
    2: "#151B23",
    3: "#1A2030",
    elevated: "#1E2639",
  },
  border: {
    subtle: "rgba(255,255,255,0.05)",
    DEFAULT: "rgba(255,255,255,0.08)",
    active: "rgba(34,211,238,0.4)",
  },
  text: {
    primary: "#F4F7FA",
    secondary: "#8B96A5",
    muted: "#55616E",
    disabled: "#3A4557",
  },
  accent: {
    cyan: "#22D3EE",
    cyanDim: "#0891B2",
    blue: "#3B82F6",
    violet: "#7C3AED",
    violetSoft: "#A78BFA",
  },
  status: {
    success: "#10B981",
    warning: "#F59E0B",
    critical: "#EF4444",
    info: "#22D3EE",
  },
  agent: {
    triage: "#22D3EE",
    bed: "#3B82F6",
    doctor: "#10B981",
    resource: "#F59E0B",
    coordinator: "#7C3AED",
    safety: "#EF4444",
    xai: "#A78BFA",
  },
} as const;

export const spacing = {
  sidebarWidth: "64px",
  sidebarExpandedWidth: "260px",
  topBarHeight: "60px",
  contentPadding: "32px",
} as const;

export const typography = {
  fontDisplay: "'Manrope', system-ui, sans-serif",
  fontBody: "'Inter', system-ui, sans-serif",
  fontMono: "'JetBrains Mono', 'Fira Code', monospace",
} as const;

export const agentColors: Record<string, string> = {
  TRIAGE: colors.agent.triage,
  BED: colors.agent.bed,
  DOCTOR: colors.agent.doctor,
  RESOURCE: colors.agent.resource,
  COORDINATOR: colors.agent.coordinator,
  SAFETY: colors.agent.safety,
  XAI: colors.agent.xai,
};
