import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { Network, ArrowLeft } from "lucide-react";
import { motion } from "framer-motion";
import { joinHospital } from "../api/auth";
import { useAuthStore } from "../stores/authStore";

export default function JoinHospital() {
  const navigate = useNavigate();
  const setSession = useAuthStore((s) => s.setSession);
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    hospital_code: "",
    requested_role: "VIEWER",
  });

  const mutation = useMutation({
    mutationFn: joinHospital,
    onSuccess: (data) => {
      setSession(data);
      navigate("/dashboard");
    },
  });

  const update = (field: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setForm((f) => ({ ...f, [field]: e.target.value }));

  return (
    <div className="min-h-screen flex items-center justify-center p-6" style={{ background: "#05070A", color: "#F4F7FA" }}>
      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45, ease: [0.16, 1, 0.3, 1] }}
        className="w-full max-w-lg p-8 sm:p-10 rounded-2xl"
        style={{
          background: "rgba(17,22,29,0.8)",
          border: "1px solid rgba(255,255,255,0.08)",
          backdropFilter: "blur(20px)",
          boxShadow: "0 24px 60px rgba(0,0,0,0.6)",
        }}
      >
        <header className="mb-8">
          <div className="flex items-center gap-2 mb-3">
            <div
              className="w-8 h-8 rounded-xl flex items-center justify-center"
              style={{ background: "rgba(34,211,238,0.1)", border: "1px solid rgba(34,211,238,0.25)" }}
            >
              <Network className="w-4 h-4 text-cyan" />
            </div>
            <span className="label-caps text-cyan">Join Workspace</span>
          </div>
          <h1 className="font-display font-extrabold text-2xl text-ink">Join Existing Hospital</h1>
          <p className="text-sm mt-1" style={{ color: "#8B96A5" }}>
            Enter your Organization ID to connect to your team's live intelligence layer.
          </p>
        </header>

        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault();
            mutation.mutate(form);
          }}
        >
          <div className="space-y-1.5">
            <label className="label-caps">Full Name</label>
            <input
              className="field"
              placeholder="Dr. Evelyn Harper"
              value={form.full_name}
              onChange={update("full_name")}
              required
            />
          </div>

          <div className="space-y-1.5">
            <label className="label-caps">Work Email</label>
            <input
              type="email"
              className="field"
              placeholder="evelyn.harper@hospital.org"
              value={form.email}
              onChange={update("email")}
              required
            />
          </div>

          <div className="space-y-1.5">
            <label className="label-caps">Password (min 8 characters)</label>
            <input
              type="password"
              minLength={8}
              className="field"
              value={form.password}
              onChange={update("password")}
              required
            />
          </div>

          <div className="space-y-1.5">
            <label className="label-caps">Organization / Hospital ID</label>
            <input
              placeholder="HOSP-8472"
              className="field font-mono"
              value={form.hospital_code}
              onChange={update("hospital_code")}
              required
            />
          </div>

          <div className="space-y-1.5">
            <label className="label-caps">Requested Role</label>
            <select
              className="field"
              value={form.requested_role}
              onChange={update("requested_role")}
            >
              <option value="VIEWER">Viewer</option>
              <option value="OPERATIONS_MANAGER">Operations Manager</option>
              <option value="RESEARCHER">Researcher</option>
              <option value="CLINICAL_REVIEWER">Clinical Reviewer</option>
              <option value="DATA_MANAGER">Data Manager</option>
            </select>
          </div>

          {mutation.isError && (
            <div
              className="p-3 rounded-lg text-xs text-critical font-medium"
              style={{ background: "rgba(239,68,68,0.08)", border: "1px solid rgba(239,68,68,0.2)" }}
            >
              {(mutation.error as { response?: { data?: { detail?: string } } })?.response?.data
                ?.detail || "Could not join hospital. Please check credentials and ID."}
            </div>
          )}

          <div className="pt-2">
            <button
              type="submit"
              disabled={mutation.isPending}
              className="btn-primary w-full py-3 text-sm"
            >
              {mutation.isPending ? "Connecting to Workspace…" : "Join Hospital Workspace"}
            </button>
          </div>
        </form>

        <p className="mt-6 text-center text-xs" style={{ color: "#8B96A5" }}>
          <Link to="/signup" className="text-cyan hover:underline flex items-center justify-center gap-1.5">
            <ArrowLeft className="w-3.5 h-3.5" /> Back to Account Selection
          </Link>
        </p>
      </motion.div>
    </div>
  );
}
