import { useState } from "react";
import {
  Users, Activity, FileSpreadsheet, ShieldCheck,
  Layers, Search, BarChart3, HelpCircle
} from "lucide-react";
import { motion } from "framer-motion";
import type { DatasetAnalysis, Dataset } from "../../api/datasets";

// ── Stat Card Component ───────────────────────────────────────────────────────
export function DatasetStatCard({
  label,
  value,
  icon: Icon,
  accent = "#38BDF8",
  sub,
  isAvailable = true,
}: {
  label: string;
  value: string | number;
  icon: typeof Users;
  accent?: string;
  sub?: string;
  isAvailable?: boolean;
}) {
  return (
    <div
      className="rounded-2xl p-5 flex flex-col justify-between group transition-all duration-300 shadow-xl"
      style={{
        background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)",
        border: `1px solid ${accent}25`,
        backdropFilter: "blur(16px)",
      }}
    >
      <div className="flex items-start justify-between mb-4">
        <span className="label-caps text-slate-400">{label}</span>
        <div
          className="w-8 h-8 rounded-xl flex items-center justify-center"
          style={{ background: `${accent}18`, border: `1px solid ${accent}35` }}
        >
          <Icon className="w-4 h-4" style={{ color: accent }} />
        </div>
      </div>

      <div>
        <div
          className="font-display font-extrabold tracking-tight"
          style={{ fontSize: "clamp(22px, 2.5vw, 30px)", color: isAvailable ? "#FFFFFF" : "#64748B", lineHeight: 1 }}
        >
          {isAvailable ? (typeof value === "number" ? value.toLocaleString() : value) : "N/A"}
        </div>
        {sub && (
          <p className="text-xs mt-1.5 font-mono text-slate-400 truncate">{sub}</p>
        )}
      </div>
    </div>
  );
}

// ── Column Detection Card ─────────────────────────────────────────────────────
export function ColumnDetectionCard({ detected }: { detected: DatasetAnalysis["detected_columns"] }) {
  const fields = [
    { key: "patient_id", label: "Patient Identifier", target: "patient_id" },
    { key: "problem", label: "Diagnosis / Problem", target: "diagnosis" },
    { key: "age", label: "Patient Age", target: "age" },
    { key: "gender", label: "Patient Gender", target: "gender" },
    { key: "severity", label: "Acuity / Priority", target: "severity" },
    { key: "date", label: "Timestamp / Date", target: "arrival_time" },
  ];

  return (
    <div
      className="rounded-3xl p-6 shadow-xl"
      style={{
        background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)",
        border: "1px solid rgba(56,189,248,0.18)",
      }}
    >
      <div className="flex items-center justify-between pb-4 border-b border-[rgba(56,189,248,0.12)] mb-5">
        <div className="flex items-center gap-2.5">
          <Layers className="w-5 h-5 text-cyan" />
          <h3 className="font-display text-base font-bold text-white">Automatic Column Detection</h3>
        </div>
        <span className="label-caps text-slate-400 text-[10px]">Dataset-Agnostic Schema Parser</span>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        {fields.map((f) => {
          const matchedCol = detected ? (detected as any)[f.key] : null;
          const isFound = Boolean(matchedCol);

          return (
            <div
              key={f.key}
              className="p-3 rounded-2xl flex flex-col justify-between"
              style={{
                background: isFound ? "rgba(56,189,248,0.06)" : "rgba(255,255,255,0.02)",
                border: isFound ? "1px solid rgba(56,189,248,0.25)" : "1px solid rgba(255,255,255,0.06)",
              }}
            >
              <div>
                <span className="text-[10px] uppercase font-mono tracking-wider text-slate-400 block mb-1">
                  {f.label}
                </span>
                <p className="font-mono text-xs font-bold truncate" style={{ color: isFound ? "#38BDF8" : "#64748B" }}>
                  {isFound ? matchedCol : "NOT DETECTED"}
                </p>
              </div>
              <div className="mt-2 pt-2 border-t border-white/[0.04] flex items-center justify-between">
                <span className="text-[9px] font-mono text-slate-500">Target</span>
                <span className="text-[9px] font-mono text-slate-400">`{f.target}`</span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

// ── Horizontal Problem Distribution Bar Chart ────────────────────────────────
export function ProblemDistributionChart({ distribution }: { distribution: DatasetAnalysis["problem_distribution"] }) {
  if (!distribution || distribution.length === 0) {
    return (
      <div
        className="rounded-3xl p-8 text-center shadow-xl"
        style={{
          background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)",
          border: "1px solid rgba(56,189,248,0.18)",
        }}
      >
        <HelpCircle className="w-8 h-8 mx-auto mb-2 text-slate-500" />
        <p className="text-sm text-slate-400 font-medium">
          Medical problem analysis unavailable because no compatible diagnosis/problem column was detected.
        </p>
      </div>
    );
  }

  const maxCount = Math.max(1, ...distribution.map((d) => d.unique_patient_count));
  const topProblems = distribution.slice(0, 10);

  return (
    <div
      className="rounded-3xl p-6 lg:p-8 shadow-2xl space-y-6"
      style={{
        background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)",
        border: "1px solid rgba(56,189,248,0.18)",
      }}
    >
      <div className="flex items-center justify-between pb-4 border-b border-[rgba(56,189,248,0.12)]">
        <div className="flex items-center gap-2.5">
          <BarChart3 className="w-5 h-5 text-cyan" />
          <div>
            <h3 className="font-display text-base font-bold text-white">Problem Distribution</h3>
            <p className="text-xs text-slate-400">Relative share of unique patients per medical condition</p>
          </div>
        </div>
        <span className="label-caps text-slate-400 font-mono text-xs">
          Top {topProblems.length} of {distribution.length} conditions
        </span>
      </div>

      <div className="space-y-4">
        {topProblems.map((item, index) => {
          const widthPct = Math.max(4, Math.round((item.unique_patient_count / maxCount) * 100));

          // Alternating colors for distinct visualization
          const barColor =
            index === 0
              ? "#38BDF8"
              : index === 1
              ? "#10B981"
              : index === 2
              ? "#F59E0B"
              : index === 3
              ? "#8B5CF6"
              : "#64748B";

          return (
            <div key={item.problem} className="space-y-1.5">
              <div className="flex items-center justify-between text-xs font-mono">
                <span className="font-bold text-white truncate max-w-[65%]">
                  {index + 1}. {item.problem}
                </span>
                <div className="flex items-center gap-3 text-slate-400">
                  <span className="text-white font-bold">{item.unique_patient_count.toLocaleString()} patients</span>
                  <span className="text-slate-500">·</span>
                  <span className="text-cyan">{item.percentage}%</span>
                </div>
              </div>

              {/* Progress Track */}
              <div className="h-3 rounded-full bg-slate-900 overflow-hidden border border-white/[0.04]">
                <motion.div
                  initial={{ width: 0 }}
                  animate={{ width: `${widthPct}%` }}
                  transition={{ duration: 0.6, delay: index * 0.05 }}
                  className="h-full rounded-full shadow-sm"
                  style={{
                    background: `linear-gradient(90deg, ${barColor} 0%, ${barColor}99 100%)`,
                    boxShadow: `0 0 10px ${barColor}40`,
                  }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

// ── Common Problems Table ─────────────────────────────────────────────────────
export function CommonProblemsTable({ distribution }: { distribution: DatasetAnalysis["problem_distribution"] }) {
  const [searchTerm, setSearchTerm] = useState("");

  if (!distribution || distribution.length === 0) {
    return null;
  }

  const filtered = distribution.filter((d) =>
    d.problem.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div
      className="rounded-3xl overflow-hidden shadow-2xl"
      style={{
        background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)",
        border: "1px solid rgba(56,189,248,0.18)",
      }}
    >
      <div className="p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[rgba(56,189,248,0.12)]">
        <div>
          <div className="flex items-center gap-2">
            <Activity className="w-5 h-5 text-emerald" />
            <h3 className="font-display text-base font-bold text-white">Most Common Patient Problems</h3>
          </div>
          <p className="text-xs text-slate-400 mt-0.5">
            Normalized diagnostic clusters grouped by unique patients & record volume
          </p>
        </div>

        <div className="relative w-full sm:w-64">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder="Search problems..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full bg-slate-900 border border-slate-700 text-white rounded-xl pl-9 pr-3 py-2 text-xs focus:outline-none focus:border-cyan"
          />
        </div>
      </div>

      <div className="overflow-x-auto max-h-96">
        <table className="w-full text-left font-mono text-xs">
          <thead className="sticky top-0 bg-slate-950/90 backdrop-blur-md">
            <tr className="border-b border-[rgba(56,189,248,0.12)]">
              <th className="px-5 py-3 label-caps text-slate-400">Rank</th>
              <th className="px-5 py-3 label-caps text-slate-400">Medical Problem</th>
              <th className="px-5 py-3 label-caps text-slate-400 text-right">Unique Patients</th>
              <th className="px-5 py-3 label-caps text-slate-400 text-right">Record Count</th>
              <th className="px-5 py-3 label-caps text-slate-400 text-right">Share (%)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/[0.04]">
            {filtered.slice(0, 50).map((item, index) => (
              <tr key={item.problem} className="hover:bg-white/[0.03] transition-colors">
                <td className="px-5 py-3.5 text-slate-500 font-bold">#{index + 1}</td>
                <td className="px-5 py-3.5 text-white font-medium">{item.problem}</td>
                <td className="px-5 py-3.5 text-right font-bold text-cyan">
                  {item.unique_patient_count.toLocaleString()}
                </td>
                <td className="px-5 py-3.5 text-right text-slate-300">
                  {item.record_count.toLocaleString()}
                </td>
                <td className="px-5 py-3.5 text-right font-bold text-emerald">{item.percentage}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

// ── Raw Dataset Sample Table ──────────────────────────────────────────────────
export function DatasetSampleTable({ rawData }: { rawData: any[] }) {
  const [currentPage, setCurrentPage] = useState(0);
  const pageSize = 10;

  if (!rawData || rawData.length === 0) return null;

  const columns = Object.keys(rawData[0] || {});
  const totalPages = Math.ceil(rawData.length / pageSize);
  const pageRows = rawData.slice(currentPage * pageSize, (currentPage + 1) * pageSize);

  return (
    <div
      className="rounded-3xl overflow-hidden shadow-2xl space-y-3"
      style={{
        background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)",
        border: "1px solid rgba(56,189,248,0.18)",
      }}
    >
      <div className="p-6 flex items-center justify-between border-b border-[rgba(56,189,248,0.12)]">
        <div className="flex items-center gap-2">
          <FileSpreadsheet className="w-5 h-5 text-cyan" />
          <h3 className="font-display text-base font-bold text-white">Dataset Records Sample Preview</h3>
        </div>
        <span className="text-xs font-mono text-slate-400">
          Showing {pageRows.length} of {rawData.length} sample rows
        </span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left font-mono text-xs">
          <thead>
            <tr className="border-b border-[rgba(56,189,248,0.12)] bg-black/30">
              {columns.map((c) => (
                <th key={c} className="px-4 py-3 label-caps text-slate-400 whitespace-nowrap">
                  {c}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-white/[0.04]">
            {pageRows.map((row, idx) => (
              <tr key={idx} className="hover:bg-white/[0.02] transition-colors">
                {columns.map((c) => (
                  <td key={c} className="px-4 py-3 text-slate-300 max-w-xs truncate">
                    {row[c] !== null && row[c] !== undefined ? String(row[c]) : "—"}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {totalPages > 1 && (
        <div className="p-4 flex items-center justify-between border-t border-[rgba(56,189,248,0.1)] text-xs font-mono">
          <button
            disabled={currentPage === 0}
            onClick={() => setCurrentPage((p) => Math.max(0, p - 1))}
            className="px-3 py-1.5 rounded-xl bg-slate-900 border border-slate-700 text-white disabled:opacity-40 cursor-pointer"
          >
            Previous
          </button>
          <span className="text-slate-400">
            Page {currentPage + 1} of {totalPages}
          </span>
          <button
            disabled={currentPage >= totalPages - 1}
            onClick={() => setCurrentPage((p) => Math.min(totalPages - 1, p + 1))}
            className="px-3 py-1.5 rounded-xl bg-slate-900 border border-slate-700 text-white disabled:opacity-40 cursor-pointer"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}

// ── Complete Master Analysis Dashboard View ───────────────────────────────────
export function CompleteDatasetAnalysisView({
  analysis,
  dataset,
}: {
  analysis: DatasetAnalysis;
  dataset: Dataset;
}) {
  const hasPatients = analysis?.unique_patients !== null && analysis?.unique_patients !== undefined;
  const hasProblems = analysis?.unique_problems !== null && analysis?.unique_problems !== undefined;

  return (
    <div className="space-y-8">
      {/* ── 4 Key KPI Summary Cards ── */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <DatasetStatCard
          label="TOTAL RECORDS"
          value={analysis.total_records}
          icon={FileSpreadsheet}
          accent="#38BDF8"
          sub={`${analysis.total_columns} columns in file`}
        />

        <DatasetStatCard
          label="UNIQUE PATIENTS"
          value={hasPatients ? analysis.unique_patients! : "N/A"}
          icon={Users}
          accent="#10B981"
          sub={
            hasPatients
              ? `From column '${analysis.detected_columns?.patient_id}'`
              : "No patient ID column detected"
          }
          isAvailable={hasPatients}
        />

        <DatasetStatCard
          label="MEDICAL PROBLEMS"
          value={hasProblems ? analysis.unique_problems! : "N/A"}
          icon={Activity}
          accent="#F59E0B"
          sub={
            hasProblems
              ? `From column '${analysis.detected_columns?.problem}'`
              : "No diagnosis column detected"
          }
          isAvailable={hasProblems}
        />

        <DatasetStatCard
          label="DATA QUALITY"
          value={`${analysis.data_quality_pct}%`}
          icon={ShieldCheck}
          accent={analysis.data_quality_pct > 85 ? "#10B981" : "#EF4444"}
          sub={`${analysis.missing_values.toLocaleString()} missing (${analysis.missing_percentage}%)`}
        />
      </div>

      {/* ── Auto Column Detection Card ── */}
      <ColumnDetectionCard detected={analysis.detected_columns} />

      {/* ── Problem Distribution Bar Chart ── */}
      <ProblemDistributionChart distribution={analysis.problem_distribution} />

      {/* ── Common Problems Table ── */}
      <CommonProblemsTable distribution={analysis.problem_distribution} />

      {/* ── Raw Sample Records ── */}
      {dataset?.raw_data && dataset.raw_data.length > 0 && (
        <DatasetSampleTable rawData={dataset.raw_data} />
      )}
    </div>
  );
}
