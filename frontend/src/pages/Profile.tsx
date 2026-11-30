import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { User as UserIcon, Building2, ShieldCheck, Check } from "lucide-react";
import {
  fetchProfile,
  fetchProfileHospital,
  fetchProfilePatients,
  updateProfile,
  type ProfileOut,
} from "../api/profile";

const TABS = ["Overview", "Personal Details", "Hospital Details", "Patient Details"] as const;
type Tab = (typeof TABS)[number];

export default function Profile() {
  const [tab, setTab] = useState<Tab>("Overview");
  const { data: profile } = useQuery({ queryKey: ["profile"], queryFn: fetchProfile });

  return (
    <div className="space-y-8">
      {/* Profile Header */}
      <div className="flex items-center gap-6 pb-6 border-b border-white/[0.06]">
        <div
          className="w-18 h-18 rounded-2xl flex items-center justify-center flex-shrink-0"
          style={{
            background: "rgba(34,211,238,0.1)",
            border: "1px solid rgba(34,211,238,0.25)",
            boxShadow: "0 0 30px rgba(34,211,238,0.1)",
          }}
        >
          <UserIcon className="w-8 h-8 text-cyan" />
        </div>
        <div>
          <h2 className="font-display text-2xl font-bold text-ink">{profile?.full_name ?? "—"}</h2>
          <div className="flex flex-wrap gap-4 mt-2 text-xs font-medium">
            <span className="flex items-center gap-1.5 text-cyan">
              <ShieldCheck className="w-4 h-4" />
              {profile?.role.replace(/_/g, " ")}
            </span>
            <span className="flex items-center gap-1.5" style={{ color: "#8B96A5" }}>
              <Building2 className="w-4 h-4 text-cyan" />
              {profile?.hospital_name} ({profile?.hospital_code})
            </span>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-2 border-b border-white/[0.06] overflow-x-auto pb-1">
        {TABS.map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className="px-4 py-2.5 rounded-xl text-xs font-bold whitespace-nowrap transition-all"
            style={{
              background: tab === t ? "rgba(34,211,238,0.1)" : "transparent",
              color: tab === t ? "#22D3EE" : "#8B96A5",
              border: tab === t ? "1px solid rgba(34,211,238,0.3)" : "1px solid transparent",
            }}
          >
            {t}
          </button>
        ))}
      </div>

      {/* Tab Panels */}
      {tab === "Overview" && profile && <OverviewTab profile={profile} />}
      {tab === "Personal Details" && profile && <PersonalTab profile={profile} />}
      {tab === "Hospital Details" && <HospitalTab />}
      {tab === "Patient Details" && <PatientsTab />}
    </div>
  );
}

function OverviewTab({ profile }: { profile: ProfileOut }) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
      <div
        className="rounded-2xl p-6 space-y-3"
        style={{ background: "rgba(17,22,29,0.8)", border: "1px solid rgba(255,255,255,0.06)" }}
      >
        <h3 className="font-display font-bold text-sm text-ink mb-3">User Account</h3>
        <Row label="Email" value={profile.email} />
        <Row label="Job Title" value={profile.job_title || "—"} />
        <Row label="Department" value={profile.department || "—"} />
        <Row label="Status" value={profile.status} />
      </div>
      <div
        className="rounded-2xl p-6 space-y-3"
        style={{ background: "rgba(17,22,29,0.8)", border: "1px solid rgba(255,255,255,0.06)" }}
      >
        <h3 className="font-display font-bold text-sm text-ink mb-3">Hospital Association</h3>
        <Row label="Role" value={profile.role.replace(/_/g, " ")} />
        <Row label="Hospital Name" value={profile.hospital_name} />
        <Row label="Hospital Code" value={profile.hospital_code} />
      </div>
    </div>
  );
}

function PersonalTab({
  profile,
}: {
  profile: { full_name: string; phone: string; job_title: string; department: string };
}) {
  const queryClient = useQueryClient();
  const [form, setForm] = useState(profile);
  const mutation = useMutation({
    mutationFn: updateProfile,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["profile"] }),
  });

  return (
    <form
      className="rounded-2xl p-6 max-w-xl space-y-4"
      style={{ background: "rgba(17,22,29,0.8)", border: "1px solid rgba(255,255,255,0.06)" }}
      onSubmit={(e) => {
        e.preventDefault();
        mutation.mutate(form);
      }}
    >
      <Field label="Full Name">
        <input
          className="field"
          value={form.full_name}
          onChange={(e) => setForm((f) => ({ ...f, full_name: e.target.value }))}
        />
      </Field>
      <Field label="Phone Number">
        <input
          className="field"
          value={form.phone}
          onChange={(e) => setForm((f) => ({ ...f, phone: e.target.value }))}
        />
      </Field>
      <Field label="Job Title">
        <input
          className="field"
          value={form.job_title}
          onChange={(e) => setForm((f) => ({ ...f, job_title: e.target.value }))}
        />
      </Field>
      <Field label="Department">
        <input
          className="field"
          value={form.department}
          onChange={(e) => setForm((f) => ({ ...f, department: e.target.value }))}
        />
      </Field>
      <div className="pt-2 flex items-center gap-3">
        <button type="submit" disabled={mutation.isPending} className="btn-primary">
          {mutation.isPending ? "Saving…" : "Save Profile Details"}
        </button>
        {mutation.isSuccess && (
          <span className="text-xs text-success flex items-center gap-1 font-semibold">
            <Check className="w-4 h-4" /> Changes saved
          </span>
        )}
      </div>
    </form>
  );
}

function HospitalTab() {
  const { data } = useQuery({ queryKey: ["profile-hospital"], queryFn: fetchProfileHospital });
  if (!data) return <p className="text-muted text-sm">Loading hospital details…</p>;
  const { hospital, operational_summary: s } = data;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <div
        className="lg:col-span-2 rounded-2xl p-8 space-y-8"
        style={{ background: "rgba(17,22,29,0.8)", border: "1px solid rgba(255,255,255,0.06)" }}
      >
        <div className="flex items-center gap-5">
          <div
            className="w-14 h-14 rounded-2xl flex items-center justify-center flex-shrink-0"
            style={{ background: "rgba(34,211,238,0.1)", border: "1px solid rgba(34,211,238,0.25)" }}
          >
            <Building2 className="w-7 h-7 text-cyan" />
          </div>
          <div>
            <h3 className="font-display text-xl font-bold text-ink">{hospital.name}</h3>
            <p className="text-cyan font-mono text-xs mt-0.5">{hospital.public_hospital_code}</p>
          </div>
        </div>

        <div className="grid grid-cols-3 gap-6 pt-6 border-t border-white/[0.06]">
          <div>
            <p className="label-caps mb-3">General</p>
            <Row label="Type" value={hospital.hospital_type} />
            <Row label="City" value={hospital.city || "—"} />
            <Row label="Timezone" value={hospital.timezone} />
          </div>
          <div>
            <p className="label-caps mb-3">Bed Roster</p>
            <Row label="Total Beds" value={String(hospital.total_beds)} />
            <Row label="ICU Beds" value={String(hospital.icu_beds)} />
            <Row label="Emergency" value={String(hospital.emergency_beds)} />
          </div>
          <div>
            <p className="label-caps mb-3">Workforce</p>
            <Row label="Doctors" value={`${s.available_doctors}/${s.total_doctors} active`} />
            <Row label="Alerts" value={String(s.resource_alerts)} />
          </div>
        </div>
      </div>

      <div
        className="rounded-2xl p-6 space-y-5"
        style={{ background: "rgba(17,22,29,0.8)", border: "1px solid rgba(255,255,255,0.06)" }}
      >
        <h3 className="font-display font-bold text-sm text-ink">Live Operational Capacity</h3>
        <Bar label="ICU Utilization" value={s.icu_utilization_pct} />
        <Row label="Active Patients" value={String(s.active_patients)} />
        <Row label="Critical Patients" value={String(s.critical_patients)} />
        <Row label="Available Beds" value={`${s.available_beds}/${s.total_beds}`} />
      </div>
    </div>
  );
}

function PatientsTab() {
  const { data: patients } = useQuery({ queryKey: ["profile-patients"], queryFn: fetchProfilePatients });
  return (
    <div
      className="rounded-2xl overflow-hidden"
      style={{ background: "rgba(17,22,29,0.8)", border: "1px solid rgba(255,255,255,0.06)" }}
    >
      <table className="w-full text-left text-sm">
        <thead>
          <tr style={{ borderBottom: "1px solid rgba(255,255,255,0.05)" }}>
            {["Patient ID", "Age", "Gender", "Priority", "Department", "Status"].map((h) => (
              <th key={h} className="px-5 py-3.5 label-caps">{h}</th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-white/[0.04]">
          {(patients ?? []).map((p) => (
            <tr key={p.id} className="hover:bg-white/[0.02]">
              <td className="px-5 py-3.5 font-mono text-cyan text-xs font-bold">{p.public_patient_code}</td>
              <td className="px-5 py-3.5 text-xs text-ink">{p.age}</td>
              <td className="px-5 py-3.5 text-xs text-muted">{p.gender}</td>
              <td className="px-5 py-3.5 text-xs font-bold text-ink">{p.priority ?? "—"}</td>
              <td className="px-5 py-3.5 text-xs text-muted">{p.department}</td>
              <td className="px-5 py-3.5 text-xs text-cyan">{p.status}</td>
            </tr>
          ))}
          {(patients ?? []).length === 0 && (
            <tr>
              <td colSpan={6} className="px-5 py-10 text-center text-xs text-muted">
                No patients recorded for this hospital yet.
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between text-xs py-1.5">
      <span style={{ color: "#8B96A5" }}>{label}</span>
      <span className="font-medium text-ink">{value}</span>
    </div>
  );
}

function Bar({ label, value }: { label: string; value: number }) {
  return (
    <div className="space-y-1.5">
      <div className="flex justify-between text-xs">
        <span style={{ color: "#8B96A5" }}>{label}</span>
        <span className="text-cyan font-bold font-mono">{value}%</span>
      </div>
      <div className="progress-track">
        <div className="progress-fill" style={{ width: `${value}%` }} />
      </div>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="space-y-1.5">
      <label className="label-caps">{label}</label>
      {children}
    </div>
  );
}
