import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { CheckCircle2, ShieldCheck, Building2, BedDouble, FileText, ArrowRight, ArrowLeft } from "lucide-react";
import { motion } from "framer-motion";
import { registerHospital } from "../api/auth";
import { useAuthStore } from "../stores/authStore";

const STEPS = [
  { label: "Admin Profile", icon: ShieldCheck },
  { label: "Hospital Entity", icon: Building2 },
  { label: "Capacity Metrics", icon: BedDouble },
  { label: "Review & Deploy", icon: FileText },
];

export default function RegisterHospital() {
  const navigate = useNavigate();
  const setSession = useAuthStore((s) => s.setSession);
  const [step, setStep] = useState(1);
  const [form, setForm] = useState({
    admin_full_name: "",
    admin_email: "",
    admin_password: "",
    hospital_name: "",
    hospital_type: "Multi-Speciality",
    registration_number: "",
    city: "",
    timezone: "UTC",
    total_beds: 100,
    icu_beds: 10,
    emergency_beds: 15,
  });
  const [result, setResult] = useState<{ hospital_code: string } | null>(null);

  const mutation = useMutation({
    mutationFn: registerHospital,
    onSuccess: (data) => {
      setSession(data);
      setResult({ hospital_code: data.hospital_code });
      setStep(5);
    },
  });

  const update =
    (field: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
      const value = e.target.type === "number" ? Number(e.target.value) : e.target.value;
      setForm((f) => ({ ...f, [field]: value }));
    };

  if (step === 5 && result) {
    return (
      <div className="min-h-screen flex items-center justify-center p-6" style={{ background: "#05070A", color: "#F4F7FA" }}>
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          className="max-w-lg w-full p-10 rounded-2xl text-center space-y-6"
          style={{
            background: "rgba(17,22,29,0.85)",
            border: "1px solid rgba(34,211,238,0.3)",
            boxShadow: "0 0 50px rgba(34,211,238,0.12)",
          }}
        >
          <div
            className="w-18 h-18 rounded-2xl flex items-center justify-center mx-auto"
            style={{ background: "rgba(16,185,129,0.12)", border: "1px solid rgba(16,185,129,0.25)" }}
          >
            <CheckCircle2 className="w-10 h-10 text-success" />
          </div>

          <div>
            <h2 className="font-display text-2xl font-bold text-ink">Hospital Workspace Created</h2>
            <p className="text-sm text-muted mt-1">
              Live intelligence layer deployed for <span className="text-cyan font-semibold">{form.hospital_name}</span>
            </p>
          </div>

          <div
            className="p-4 rounded-xl space-y-1 font-mono"
            style={{ background: "rgba(34,211,238,0.06)", border: "1px solid rgba(34,211,238,0.2)" }}
          >
            <p className="label-caps text-cyan text-[10px]">Your Organization ID (Save this)</p>
            <p className="text-2xl font-extrabold text-cyan tracking-widest">{result.hospital_code}</p>
          </div>

          <div className="grid grid-cols-2 gap-3 text-left">
            <div className="p-3.5 rounded-xl" style={{ background: "rgba(255,255,255,0.02)", border: "1px solid rgba(255,255,255,0.06)" }}>
              <p className="label-caps">Status</p>
              <p className="text-sm font-bold text-success mt-0.5">Operational</p>
            </div>
            <div className="p-3.5 rounded-xl" style={{ background: "rgba(255,255,255,0.02)", border: "1px solid rgba(255,255,255,0.06)" }}>
              <p className="label-caps">Safety Engine</p>
              <p className="text-sm font-bold text-cyan mt-0.5">24 Rules Active</p>
            </div>
          </div>

          <button
            onClick={() => navigate("/dashboard")}
            className="btn-primary w-full py-3.5 text-sm"
          >
            Enter AI Command Center
          </button>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-6" style={{ background: "#05070A", color: "#F4F7FA" }}>
      <div className="w-full max-w-2xl">
        {/* Step tracker */}
        <div className="mb-8">
          <div className="flex justify-between items-center mb-3">
            {STEPS.map((s, i) => {
              const n = i + 1;
              const active = n === step;
              const done = n < step;
              return (
                <div key={s.label} className="flex flex-col items-center flex-1">
                  <div
                    className="w-7 h-7 rounded-xl flex items-center justify-center text-[11px] font-bold mb-1 transition-all"
                    style={{
                      background: active ? "#22D3EE" : done ? "rgba(16,185,129,0.15)" : "rgba(255,255,255,0.04)",
                      color: active ? "#05070A" : done ? "#10B981" : "#55616E",
                      border: active ? "1px solid #22D3EE" : done ? "1px solid rgba(16,185,129,0.3)" : "1px solid rgba(255,255,255,0.06)",
                    }}
                  >
                    {done ? "✓" : n}
                  </div>
                  <span
                    className="text-[10px] font-bold uppercase tracking-wider hidden sm:block"
                    style={{ color: active ? "#22D3EE" : done ? "#10B981" : "#55616E" }}
                  >
                    {s.label}
                  </span>
                </div>
              );
            })}
          </div>
          <div className="progress-track">
            <div className="progress-fill" style={{ width: `${((step - 1) / (STEPS.length - 1)) * 100}%` }} />
          </div>
        </div>

        {/* Form Container */}
        <motion.form
          key={step}
          initial={{ opacity: 0, x: 12 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -12 }}
          transition={{ duration: 0.25 }}
          className="rounded-2xl p-8 space-y-6"
          style={{
            background: "rgba(17,22,29,0.85)",
            border: "1px solid rgba(255,255,255,0.08)",
            backdropFilter: "blur(20px)",
            boxShadow: "0 24px 60px rgba(0,0,0,0.6)",
          }}
          onSubmit={(e) => {
            e.preventDefault();
            if (step < 4) {
              setStep(step + 1);
            } else {
              mutation.mutate(form);
            }
          }}
        >
          {step === 1 && (
            <div className="space-y-4">
              <div>
                <span className="label-caps text-cyan">Step 01</span>
                <h3 className="font-display text-xl font-bold text-ink mt-1">Administrator Profile</h3>
                <p className="text-xs text-muted">Primary administrator credentials for workspace management</p>
              </div>
              <div className="space-y-1.5">
                <label className="label-caps">Full Name</label>
                <input
                  className="field"
                  placeholder="Dr. Jordan Hayes"
                  value={form.admin_full_name}
                  onChange={update("admin_full_name")}
                  required
                />
              </div>
              <div className="space-y-1.5">
                <label className="label-caps">Work Email</label>
                <input
                  type="email"
                  className="field"
                  placeholder="jordan.hayes@hospital.org"
                  value={form.admin_email}
                  onChange={update("admin_email")}
                  required
                />
              </div>
              <div className="space-y-1.5">
                <label className="label-caps">Password (min 8 characters)</label>
                <input
                  type="password"
                  minLength={8}
                  className="field"
                  value={form.admin_password}
                  onChange={update("admin_password")}
                  required
                />
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-4">
              <div>
                <span className="label-caps text-cyan">Step 02</span>
                <h3 className="font-display text-xl font-bold text-ink mt-1">Hospital Entity Information</h3>
                <p className="text-xs text-muted">Facility metadata for simulation alignment</p>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="sm:col-span-2 space-y-1.5">
                  <label className="label-caps">Hospital Name</label>
                  <input
                    className="field"
                    placeholder="Metro General Hospital"
                    value={form.hospital_name}
                    onChange={update("hospital_name")}
                    required
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="label-caps">Hospital Type</label>
                  <select
                    className="field"
                    value={form.hospital_type}
                    onChange={update("hospital_type")}
                  >
                    <option>Multi-Speciality</option>
                    <option>Research Institute</option>
                    <option>Trauma Center</option>
                    <option>Pediatric Specialty</option>
                    <option>Community Clinic</option>
                  </select>
                </div>
                <div className="space-y-1.5">
                  <label className="label-caps">Registration Number</label>
                  <input
                    className="field font-mono"
                    placeholder="REG-0000-XXXX"
                    value={form.registration_number}
                    onChange={update("registration_number")}
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="label-caps">City / Region</label>
                  <input
                    className="field"
                    placeholder="San Francisco, CA"
                    value={form.city}
                    onChange={update("city")}
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="label-caps">Timezone</label>
                  <select
                    className="field"
                    value={form.timezone}
                    onChange={update("timezone")}
                  >
                    <option value="UTC">UTC (GMT +0:00)</option>
                    <option value="EST">EST (GMT -5:00)</option>
                    <option value="PST">PST (GMT -8:00)</option>
                    <option value="IST">IST (GMT +5:30)</option>
                  </select>
                </div>
              </div>
            </div>
          )}

          {step === 3 && (
            <div className="space-y-4">
              <div>
                <span className="label-caps text-cyan">Step 03</span>
                <h3 className="font-display text-xl font-bold text-ink mt-1">Bed & Capacity Configuration</h3>
                <p className="text-xs text-muted">Initial capacity baselines for multi-agent resource allocation</p>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div className="space-y-1.5">
                  <label className="label-caps">Total Beds</label>
                  <input
                    type="number"
                    min={0}
                    className="field font-mono text-center font-bold"
                    value={form.total_beds}
                    onChange={update("total_beds")}
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="label-caps">ICU Beds</label>
                  <input
                    type="number"
                    min={0}
                    className="field font-mono text-center font-bold"
                    value={form.icu_beds}
                    onChange={update("icu_beds")}
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="label-caps">Emergency Beds</label>
                  <input
                    type="number"
                    min={0}
                    className="field font-mono text-center font-bold"
                    value={form.emergency_beds}
                    onChange={update("emergency_beds")}
                  />
                </div>
              </div>
            </div>
          )}

          {step === 4 && (
            <div className="space-y-4">
              <div>
                <span className="label-caps text-cyan">Step 04</span>
                <h3 className="font-display text-xl font-bold text-ink mt-1">Review & Deploy Workspace</h3>
              </div>
              <div className="p-4 rounded-xl space-y-2.5 text-xs divide-y divide-white/[0.06]" style={{ background: "rgba(255,255,255,0.02)", border: "1px solid rgba(255,255,255,0.06)" }}>
                <div className="flex justify-between py-1">
                  <span className="text-muted">Admin:</span>
                  <span className="font-semibold text-ink">{form.admin_full_name} · {form.admin_email}</span>
                </div>
                <div className="flex justify-between py-1">
                  <span className="text-muted">Hospital:</span>
                  <span className="font-semibold text-ink">{form.hospital_name} ({form.hospital_type})</span>
                </div>
                <div className="flex justify-between py-1">
                  <span className="text-muted">Location:</span>
                  <span className="font-semibold text-ink">{form.city || "—"} · {form.timezone}</span>
                </div>
                <div className="flex justify-between py-1">
                  <span className="text-muted">Capacity Baseline:</span>
                  <span className="font-semibold text-ink font-mono">{form.total_beds} beds · {form.icu_beds} ICU · {form.emergency_beds} ER</span>
                </div>
              </div>

              {mutation.isError && (
                <div className="p-3 rounded-lg text-xs text-critical font-medium" style={{ background: "rgba(239,68,68,0.08)", border: "1px solid rgba(239,68,68,0.2)" }}>
                  {(mutation.error as { response?: { data?: { detail?: string } } })?.response?.data
                    ?.detail || "Registration failed. Please check your details and try again."}
                </div>
              )}
            </div>
          )}

          {/* Navigation Controls */}
          <div className="flex justify-between items-center pt-4 border-t border-white/[0.06]">
            {step > 1 ? (
              <button
                type="button"
                onClick={() => setStep(step - 1)}
                className="btn-secondary"
              >
                <ArrowLeft className="w-4 h-4" /> Back
              </button>
            ) : (
              <Link to="/signup" className="btn-secondary">
                Cancel
              </Link>
            )}

            <button
              type="submit"
              disabled={mutation.isPending}
              className="btn-primary"
            >
              {step < 4 ? (
                <>
                  Continue <ArrowRight className="w-4 h-4" />
                </>
              ) : mutation.isPending ? (
                "Deploying Workspace…"
              ) : (
                "Complete & Deploy Workspace"
              )}
            </button>
          </div>
        </motion.form>
      </div>
    </div>
  );
}
