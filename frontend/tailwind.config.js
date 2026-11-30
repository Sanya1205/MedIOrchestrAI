/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        // Backgrounds (Matched directly from Cinematic Video Hospital Sky)
        bg: {
          primary: "#080D1A",
          secondary: "#0B1224",
          tertiary: "#0E172A",
        },
        surface: {
          1: "#0E172A",
          2: "#131F38",
          3: "#182848",
          elevated: "#1D3056",
        },
        // Aliases for backward compat
        background: "#080D1A",
        sidebar: "#0B1224",
        card: "#0E172A",
        surface: "#131F38",
        border: "rgba(56,189,248,0.15)",
        // Text
        ink: "#F8FAFC",
        muted: "#94A3B8",
        subtle: "#64748B",
        // Accents
        cyan: {
          DEFAULT: "#00F0FF",
          dim: "#0891B2",
          soft: "#38BDF8",
          glow: "rgba(0,240,255,0.2)",
        },
        violet: {
          DEFAULT: "#8B5CF6",
          soft: "#A78BFA",
          glow: "rgba(139,92,246,0.2)",
        },
        blue: {
          DEFAULT: "#3B82F6",
          soft: "#60A5FA",
        },
        // Semantic
        success: "#10B981",
        warning: "#F59E0B",
        critical: "#EF4444",
        info: "#22D3EE",
        // Agent colors
        agent: {
          triage: "#22D3EE",
          bed: "#3B82F6",
          doctor: "#10B981",
          resource: "#F59E0B",
          coordinator: "#7C3AED",
          safety: "#EF4444",
          xai: "#A78BFA",
        },
      },
      fontFamily: {
        display: ["Manrope", "Inter", "system-ui", "sans-serif"],
        body: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "Fira Code", "monospace"],
      },
      fontSize: {
        "2xs": ["11px", { lineHeight: "1.4", letterSpacing: "0.08em" }],
      },
      borderRadius: {
        "4xl": "2rem",
      },
      boxShadow: {
        "glow-cyan": "0 0 30px rgba(34, 211, 238, 0.18)",
        "glow-violet": "0 0 30px rgba(124, 58, 237, 0.18)",
        "glow-blue": "0 0 30px rgba(59, 130, 246, 0.18)",
        "surface": "0 4px 24px rgba(0,0,0,0.5)",
        "elevated": "0 8px 40px rgba(0,0,0,0.6)",
      },
      backdropBlur: {
        xs: "2px",
      },
      animation: {
        "pulse-slow": "pulse 3s ease-in-out infinite",
        "float": "float 6s ease-in-out infinite",
        "spin-slow": "spin 12s linear infinite",
        "stream-in": "streamIn 0.4s ease-out",
        "fade-in": "fadeIn 0.3s ease-out",
        "scale-in": "scaleIn 0.3s ease-out",
        "glow-ring": "glowRing 2.5s ease-in-out infinite",
      },
      keyframes: {
        float: {
          "0%, 100%": { transform: "translateY(0px)" },
          "50%": { transform: "translateY(-8px)" },
        },
        streamIn: {
          "0%": { opacity: "0", transform: "translateX(-12px)" },
          "100%": { opacity: "1", transform: "translateX(0)" },
        },
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        scaleIn: {
          "0%": { opacity: "0", transform: "scale(0.94)" },
          "100%": { opacity: "1", transform: "scale(1)" },
        },
        glowRing: {
          "0%, 100%": { boxShadow: "0 0 0px 0px rgba(34,211,238,0)" },
          "50%": { boxShadow: "0 0 18px 3px rgba(34,211,238,0.2)" },
        },
      },
    },
  },
  plugins: [],
};
