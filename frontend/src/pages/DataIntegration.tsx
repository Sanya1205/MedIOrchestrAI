import { useState, useRef } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  UploadCloud,
  FileSpreadsheet,
  ArrowRight,
  ArrowLeft,
  CheckCircle2,
  Play,
  Database,
  RotateCcw,
} from "lucide-react";
import { motion } from "framer-motion";
import { datasetsApi, type DatasetUploadResponse } from "../api/datasets";
import { experimentsApi } from "../api/experiments";
import { useHospitalEvents, type WsEvent } from "../hooks/useHospitalEvents";
import { CompleteDatasetAnalysisView } from "../components/datasets/DatasetAnalysisDashboard";

const STEPS = [
  "Upload",
  "Dataset Summary & XAI Analysis",
  "Column Mapping",
  "Data Quality Diagnostics",
  "Agent Capabilities",
  "Experiment Setup",
  "Run & Results",
  "Baseline & Report",
];

export default function DataIntegration() {
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [step, setStep] = useState(1);
  const [file, setFile] = useState<File | null>(null);
  const [uploadData, setUploadData] = useState<DatasetUploadResponse | null>(null);
  const [mappings, setMappings] = useState<any[]>([]);
  const [selectedScenario, setSelectedScenario] = useState("NORMAL_FLOW");
  const [selectedMethod, setSelectedMethod] = useState("PROPOSED_MULTI_AGENT");
  const [randomSeed] = useState(42);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadStatusText, setUploadStatusText] = useState<string>("UPLOADING...");
  const [uploadProgress, setUploadProgress] = useState<number>(0);
  const [isExecuting, setIsExecuting] = useState(false);
  const [experimentResult, setExperimentResult] = useState<any>(null);

  const { data: scenarios = [] } = useQuery({
    queryKey: ["scenarios"],
    queryFn: experimentsApi.getScenarios,
  });

  // Listen to real-time dataset events from WebSocket
  useHospitalEvents((event: WsEvent) => {
    const type = event.event_type;
    const payload = event.payload || {};

    if (type === "DATASET_UPLOAD_STARTED") {
      setUploadStatusText(String(payload.status || "UPLOADING..."));
      setUploadProgress(Number(payload.progress || 10));
    } else if (type === "DATASET_VALIDATING") {
      setUploadStatusText(String(payload.status || "VALIDATING CSV SCHEMA..."));
      setUploadProgress(Number(payload.progress || 30));
    } else if (type === "DATASET_ANALYZING") {
      setUploadStatusText(String(payload.status || "ANALYZING DATASET..."));
      setUploadProgress(Number(payload.progress || 55));
    } else if (type === "DATASET_ANALYSIS_PROGRESS") {
      setUploadStatusText(String(payload.status || "GENERATING PROBLEM DISTRIBUTION..."));
      setUploadProgress(Number(payload.progress || 80));
    } else if (type === "DATASET_PROCESSING_COMPLETED") {
      setUploadStatusText("COMPLETED");
      setUploadProgress(100);
    }
  });

  const handleUpload = async () => {
    if (!file) return;
    setIsUploading(true);
    setUploadStatusText("UPLOADING CSV...");
    setUploadProgress(15);

    try {
      const res = await datasetsApi.upload(file, "CUSTOM", file.name.split(".")[0]);
      setUploadData(res);
      setMappings(res.mappings ?? []);
      setUploadProgress(100);
      setStep(2);
    } catch (err: any) {
      alert(err.response?.data?.detail ?? "Failed to upload and profile dataset.");
    } finally {
      setIsUploading(false);
    }
  };

  const handleSaveMappings = async () => {
    if (!uploadData?.dataset?.id) return;
    try {
      const res = await datasetsApi.updateMappings(uploadData.dataset.id, mappings);
      setUploadData((prev: any) => ({
        ...prev,
        capabilities: res.capabilities,
      }));
      setStep(4);
    } catch (err: any) {
      alert("Failed to save mappings.");
    }
  };

  const handleRunExperiment = async () => {
    setIsExecuting(true);
    try {
      const exp = await experimentsApi.createExperiment({
        name: `Research Run - ${uploadData?.dataset?.name || "Dataset"}`,
        method: selectedMethod,
        dataset_id: uploadData?.dataset?.id,
        scenario_id: scenarios.find((s) => s.code === selectedScenario)?.id,
        random_seed: randomSeed,
      });

      const runRes = await experimentsApi.runExperiment(exp.id);
      setExperimentResult(runRes.result);
      setStep(7);
    } catch (err: any) {
      alert(err.response?.data?.detail ?? "Failed to run experiment.");
    } finally {
      setIsExecuting(false);
    }
  };

  const reset = () => {
    setStep(1);
    setFile(null);
    setUploadData(null);
    setMappings([]);
    setExperimentResult(null);
    setUploadProgress(0);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  return (
    <div className="space-y-8">
      {/* ── Header ── */}
      <div>
        <div className="flex items-center gap-2 mb-2">
          <Database className="w-4 h-4 text-cyan" />
          <span className="label-caps text-cyan font-bold">Universal Clinical Data Pipeline</span>
        </div>
        <h1 className="font-display font-extrabold text-2xl text-white tracking-tight">
          Dataset-Agnostic AI Research & Ingestion Engine
        </h1>
        <p className="text-sm mt-1 text-slate-400">
          Upload heterogeneous clinical CSV files to auto-detect schema, normalize medical problem distributions, validate privacy, and orchestrate multi-agent research.
        </p>
      </div>

      {/* ── Step Tracker ── */}
      <div className="overflow-x-auto pb-2">
        <div className="flex items-center gap-2 min-w-[780px]">
          {STEPS.map((label, i) => {
            const n = i + 1;
            const active = n === step;
            const done = n < step;
            return (
              <div key={label} className="flex items-center gap-2 flex-1">
                <button
                  onClick={() => done && setStep(n)}
                  disabled={!done && !active}
                  className="flex items-center gap-2 px-3.5 py-2.5 rounded-xl text-xs font-bold flex-1 justify-center transition-all cursor-pointer disabled:cursor-not-allowed"
                  style={{
                    background: active
                      ? "rgba(56,189,248,0.15)"
                      : done
                      ? "rgba(16,185,129,0.1)"
                      : "rgba(255,255,255,0.02)",
                    color: active ? "#38BDF8" : done ? "#10B981" : "#64748B",
                    border: active
                      ? "1px solid rgba(56,189,248,0.4)"
                      : done
                      ? "1px solid rgba(16,185,129,0.3)"
                      : "1px solid rgba(255,255,255,0.06)",
                  }}
                >
                  {done ? (
                    <CheckCircle2 className="w-3.5 h-3.5 text-emerald flex-shrink-0" />
                  ) : (
                    <span className="w-4 h-4 rounded-full flex items-center justify-center text-[10px] font-mono font-bold bg-white/[0.08]">
                      {n}
                    </span>
                  )}
                  <span className="truncate">{label}</span>
                </button>
                {i < STEPS.length - 1 && (
                  <ArrowRight className="w-3 h-3 text-slate-600 flex-shrink-0" />
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* ── STEP 1: UPLOAD DATA ── */}
      {step === 1 && (
        <motion.section
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          className="rounded-3xl p-8 space-y-6 shadow-2xl"
          style={{
            background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)",
            border: "1px solid rgba(56,189,248,0.18)",
          }}
        >
          <div>
            <span className="label-caps text-cyan">Step 01</span>
            <h3 className="font-display text-xl font-bold text-white mt-1">
              Ingest Clinical CSV Dataset
            </h3>
            <p className="text-xs text-slate-400 mt-1">
              Upload patient cohort records, vitals rosters, diagnosis tables, or custom EHR CSVs. The backend will parse, validate, and compute problem statistics.
            </p>
          </div>

          <label
            htmlFor="import-file"
            className="flex flex-col items-center justify-center gap-4 border-2 border-dashed rounded-3xl py-16 cursor-pointer transition-all group"
            style={{
              borderColor: file ? "rgba(56,189,248,0.5)" : "rgba(255,255,255,0.1)",
              background: "rgba(5,7,10,0.5)",
            }}
          >
            <div
              className="w-16 h-16 rounded-2xl flex items-center justify-center transition-all group-hover:scale-105"
              style={{
                background: "rgba(56,189,248,0.12)",
                border: "1px solid rgba(56,189,248,0.3)",
                boxShadow: "0 0 30px rgba(56,189,248,0.15)",
              }}
            >
              <UploadCloud className="w-8 h-8 text-cyan" />
            </div>

            {file ? (
              <div
                className="flex items-center gap-3 px-5 py-2.5 rounded-xl text-sm font-semibold"
                style={{
                  background: "rgba(56,189,248,0.1)",
                  border: "1px solid rgba(56,189,248,0.3)",
                  color: "#FFFFFF",
                }}
              >
                <FileSpreadsheet className="w-5 h-5 text-cyan" />
                <span>{file.name}</span>
                <span className="text-xs font-mono text-cyan">({(file.size / 1024).toFixed(1)} KB)</span>
              </div>
            ) : (
              <div className="text-center space-y-1.5">
                <p className="text-sm font-semibold text-white">
                  Click to select or drag & drop clinical dataset CSV
                </p>
                <p className="text-xs text-slate-400">Supported formats: CSV, XLSX, XLS, JSON</p>
              </div>
            )}

            <input
              ref={fileInputRef}
              id="import-file"
              type="file"
              accept=".csv,.xlsx,.xls,.json"
              className="hidden"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
          </label>

          {/* Real-Time Processing Status Bar */}
          {isUploading && (
            <div className="p-4 rounded-2xl bg-black/40 border border-cyan/30 space-y-2">
              <div className="flex items-center justify-between text-xs font-mono">
                <span className="text-cyan font-bold animate-pulse">{uploadStatusText}</span>
                <span className="text-slate-400">{uploadProgress}%</span>
              </div>
              <div className="h-2 rounded-full bg-slate-900 overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-cyan to-blue-500 transition-all duration-300 rounded-full"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            </div>
          )}

          <div className="flex justify-end pt-2">
            <button
              disabled={!file || isUploading}
              onClick={handleUpload}
              className="btn-primary py-3 px-8 cursor-pointer shadow-lg shadow-cyan-500/20"
            >
              {isUploading ? "Processing Dataset..." : "Upload & Analyze Dataset"}
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </motion.section>
      )}

      {/* ── STEP 2: SUMMARY & XAI DATASET ANALYSIS DASHBOARD ── */}
      {step === 2 && uploadData && uploadData.analysis && (
        <motion.section
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          className="space-y-8"
        >
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-6 rounded-3xl bg-slate-900/60 border border-[rgba(56,189,248,0.2)]">
            <div>
              <span className="label-caps text-cyan">Step 02 · Analysis Results</span>
              <h2 className="font-display text-xl font-bold text-white mt-1">
                {uploadData.filename} Analysis Dashboard
              </h2>
              <p className="text-xs text-slate-400">
                Server-side calculated record metrics, unique patient counts, and normalized problem distributions
              </p>
            </div>

            <div className="flex items-center gap-3">
              <button onClick={reset} className="btn-secondary text-xs">
                <RotateCcw className="w-3.5 h-3.5" /> New Upload
              </button>
              <button onClick={() => setStep(3)} className="btn-primary text-xs">
                Proceed to Mapping <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </div>

          {/* Master Analysis Visual Dashboard */}
          <CompleteDatasetAnalysisView
            analysis={uploadData.analysis}
            dataset={uploadData.dataset}
          />

          <div className="flex justify-between pt-4">
            <button onClick={() => setStep(1)} className="btn-secondary text-xs">
              <ArrowLeft className="w-4 h-4" /> Back to Upload
            </button>
            <button onClick={() => setStep(3)} className="btn-primary text-xs">
              Proceed to Column Mapping <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </motion.section>
      )}

      {/* ── STEP 3: AUTOMATIC & MANUAL COLUMN MAPPING ── */}
      {step === 3 && uploadData && (
        <motion.section
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          className="rounded-3xl p-8 space-y-6 shadow-2xl"
          style={{
            background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)",
            border: "1px solid rgba(56,189,248,0.18)",
          }}
        >
          <div className="flex items-center justify-between pb-4 border-b border-[rgba(56,189,248,0.12)]">
            <div>
              <span className="label-caps text-cyan">Step 03</span>
              <h3 className="font-display text-xl font-bold text-white mt-1">
                Schema Detection & Canonical Field Mapping
              </h3>
              <p className="text-xs text-slate-400 mt-1">
                Columns automatically mapped via semantic synonym graphs. Review or re-assign any target concept below.
              </p>
            </div>
          </div>

          <div className="overflow-x-auto rounded-2xl border border-white/[0.06]">
            <table className="w-full text-left text-xs font-mono">
              <thead className="bg-slate-950/80 border-b border-white/[0.06]">
                <tr>
                  <th className="p-3.5 label-caps text-slate-400">Source Column</th>
                  <th className="p-3.5 label-caps text-slate-400">Normalized Framework Target</th>
                  <th className="p-3.5 label-caps text-slate-400">Confidence</th>
                  <th className="p-3.5 label-caps text-slate-400">Method</th>
                  <th className="p-3.5 label-caps text-slate-400">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.04]">
                {mappings.map((m, idx) => (
                  <tr key={m.source_column} className="hover:bg-white/[0.02]">
                    <td className="p-3.5 font-semibold text-white">{m.source_column}</td>
                    <td className="p-3.5">
                      <select
                        className="field !w-56 text-xs py-1.5 px-3 bg-slate-900 border border-slate-700 text-white rounded-xl"
                        value={m.normalized_field}
                        onChange={(e) => {
                          const val = e.target.value;
                          setMappings((prev) =>
                            prev.map((item, i) =>
                              i === idx ? { ...item, normalized_field: val, approved: true } : item
                            )
                          );
                        }}
                      >
                        <option value="">-- Unmapped / Skip --</option>
                        <optgroup label="Patient & Vitals">
                          <option value="patient_id">patient_id</option>
                          <option value="diagnosis">diagnosis / problem</option>
                          <option value="age">age</option>
                          <option value="gender">gender</option>
                          <option value="department">department</option>
                          <option value="arrival_time">arrival_time</option>
                          <option value="arrival_mode">arrival_mode</option>
                          <option value="heart_rate">heart_rate</option>
                          <option value="spo2">spo2</option>
                          <option value="systolic_bp">systolic_bp</option>
                          <option value="diastolic_bp">diastolic_bp</option>
                          <option value="temperature">temperature</option>
                          <option value="emergency_status">emergency_status</option>
                          <option value="symptoms">symptoms</option>
                        </optgroup>
                        <optgroup label="Beds">
                          <option value="bed_id">bed_id</option>
                          <option value="bed_department">bed_department</option>
                          <option value="bed_type">bed_type</option>
                          <option value="bed_status">bed_status</option>
                        </optgroup>
                        <optgroup label="Doctors & Staff">
                          <option value="doctor_id">doctor_id</option>
                          <option value="doctor_name">doctor_name</option>
                          <option value="specialty">specialty</option>
                          <option value="doctor_workload">doctor_workload</option>
                          <option value="doctor_max_workload">doctor_max_workload</option>
                        </optgroup>
                        <optgroup label="Resources">
                          <option value="resource_id">resource_id</option>
                          <option value="resource_type">resource_type</option>
                          <option value="total_quantity">total_quantity</option>
                          <option value="available_quantity">available_quantity</option>
                          <option value="critical_threshold">critical_threshold</option>
                        </optgroup>
                      </select>
                    </td>
                    <td className="p-3.5">
                      <span className={`font-mono font-bold ${m.confidence >= 0.8 ? "text-emerald" : m.confidence > 0 ? "text-amber-400" : "text-slate-500"}`}>
                        {(m.confidence * 100).toFixed(0)}%
                      </span>
                    </td>
                    <td className="p-3.5 text-slate-400 capitalize font-mono">{m.mapping_method}</td>
                    <td className="p-3.5">
                      {m.normalized_field ? (
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald/10 text-emerald border border-emerald/30">
                          MAPPED
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-slate-800 text-slate-400">
                          UNMAPPED
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="flex justify-between pt-4">
            <button onClick={() => setStep(2)} className="btn-secondary text-xs">
              <ArrowLeft className="w-4 h-4" /> Back to Summary
            </button>
            <button onClick={handleSaveMappings} className="btn-primary text-xs">
              Save Mappings & Check Quality <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </motion.section>
      )}

      {/* ── STEP 4: DATA QUALITY DIAGNOSTICS ── */}
      {step === 4 && uploadData && (
        <motion.section
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          className="rounded-3xl p-8 space-y-6 shadow-2xl"
          style={{
            background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)",
            border: "1px solid rgba(56,189,248,0.18)",
          }}
        >
          <div className="flex items-center justify-between pb-4 border-b border-[rgba(56,189,248,0.12)]">
            <div>
              <span className="label-caps text-cyan">Step 04</span>
              <h3 className="font-display text-xl font-bold text-white mt-1">
                Data Quality & Clinical Anomaly Scan
              </h3>
            </div>
            <span className="text-2xl font-mono font-bold text-emerald">
              Score: {uploadData.quality.overall_score}%
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="p-4 rounded-2xl bg-black/40 border border-white/[0.06]">
              <span className="label-caps text-slate-400">Missing Values Rate</span>
              <p className="text-2xl font-bold font-mono text-cyan mt-1">
                {uploadData.quality.missing_values_pct}%
              </p>
            </div>
            <div className="p-4 rounded-2xl bg-black/40 border border-white/[0.06]">
              <span className="label-caps text-slate-400">Duplicate Rows</span>
              <p className="text-2xl font-bold font-mono text-white mt-1">
                {uploadData.quality.duplicates_pct}%
              </p>
            </div>
            <div className="p-4 rounded-2xl bg-black/40 border border-white/[0.06]">
              <span className="label-caps text-slate-400">Invalid Outliers</span>
              <p className="text-2xl font-bold font-mono text-emerald mt-1">
                {uploadData.quality.invalid_values_pct}%
              </p>
            </div>
          </div>

          <div className="flex justify-between pt-4">
            <button onClick={() => setStep(3)} className="btn-secondary text-xs">
              <ArrowLeft className="w-4 h-4" /> Back to Mapping
            </button>
            <button onClick={() => setStep(5)} className="btn-primary text-xs">
              Review Agent Capabilities <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </motion.section>
      )}

      {/* ── STEP 5: AGENT CAPABILITIES ── */}
      {step === 5 && uploadData && (
        <motion.section
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          className="rounded-3xl p-8 space-y-6 shadow-2xl"
          style={{
            background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)",
            border: "1px solid rgba(56,189,248,0.18)",
          }}
        >
          <div>
            <span className="label-caps text-cyan">Step 05</span>
            <h3 className="font-display text-xl font-bold text-white mt-1">
              Multi-Agent System Readiness Matrix
            </h3>
            <p className="text-xs text-slate-400 mt-1">
              Validation of which autonomous agents are ready to orchestrate over this dataset.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {Object.entries(uploadData.capabilities?.capabilities ?? {}).map(([agentKey, detail]: [string, any]) => (
              <div key={agentKey} className="p-4 rounded-2xl bg-black/40 border border-white/[0.06] flex items-start justify-between">
                <div>
                  <h4 className="font-display font-bold text-white text-sm capitalize">
                    {agentKey.replace(/_/g, " ")} Agent
                  </h4>
                  <p className="text-xs text-slate-400 mt-1">{detail.reason}</p>
                </div>
                <span className={`px-2.5 py-1 rounded-full text-[10px] font-bold uppercase font-mono ${detail.status === "FULLY_SUPPORTED" ? "bg-emerald/10 text-emerald border border-emerald/30" : "bg-amber-400/10 text-amber-400 border border-amber-400/30"}`}>
                  {detail.status}
                </span>
              </div>
            ))}
          </div>

          <div className="flex justify-between pt-4">
            <button onClick={() => setStep(4)} className="btn-secondary text-xs">
              <ArrowLeft className="w-4 h-4" /> Back to Quality
            </button>
            <button onClick={() => setStep(6)} className="btn-primary text-xs">
              Setup Comparative Experiment <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </motion.section>
      )}

      {/* ── STEP 6: EXPERIMENT SETUP ── */}
      {step === 6 && uploadData && (
        <motion.section
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          className="rounded-3xl p-8 space-y-6 shadow-2xl"
          style={{
            background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)",
            border: "1px solid rgba(56,189,248,0.18)",
          }}
        >
          <div>
            <span className="label-caps text-cyan">Step 06</span>
            <h3 className="font-display text-xl font-bold text-white mt-1">
              Configure Research Simulation Experiment
            </h3>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="label-caps text-slate-400 mb-1.5 block">Stress Scenario</label>
              <select
                className="field w-full bg-slate-900 border border-slate-700 text-white rounded-xl p-3 text-sm font-mono"
                value={selectedScenario}
                onChange={(e) => setSelectedScenario(e.target.value)}
              >
                {scenarios.map((s: any) => (
                  <option key={s.code} value={s.code}>
                    {s.name} ({s.code})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="label-caps text-slate-400 mb-1.5 block">Allocation Method</label>
              <select
                className="field w-full bg-slate-900 border border-slate-700 text-white rounded-xl p-3 text-sm font-mono"
                value={selectedMethod}
                onChange={(e) => setSelectedMethod(e.target.value)}
              >
                <option value="PROPOSED_MULTI_AGENT">Coordinated Multi-Agent System (Proposed)</option>
                <option value="INDEPENDENT_AGENTS">Independent Agents (Baseline A)</option>
                <option value="RULE_BASED">Rule-Based Clinical Protocol (Baseline B)</option>
              </select>
            </div>
          </div>

          <div className="flex justify-between pt-4">
            <button onClick={() => setStep(5)} className="btn-secondary text-xs">
              <ArrowLeft className="w-4 h-4" /> Back to Capabilities
            </button>
            <button
              disabled={isExecuting}
              onClick={handleRunExperiment}
              className="btn-primary text-xs cursor-pointer shadow-lg shadow-cyan-500/20"
            >
              {isExecuting ? "Executing Simulation..." : "Launch Research Experiment"} <Play className="w-4 h-4" />
            </button>
          </div>
        </motion.section>
      )}

      {/* ── STEP 7: RESULTS ── */}
      {step === 7 && experimentResult && (
        <motion.section
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          className="rounded-3xl p-8 space-y-6 shadow-2xl"
          style={{
            background: "linear-gradient(135deg, rgba(14,23,42,0.85) 0%, rgba(8,13,26,0.95) 100%)",
            border: "1px solid rgba(56,189,248,0.18)",
          }}
        >
          <div className="flex items-center justify-between pb-4 border-b border-[rgba(56,189,248,0.12)]">
            <div>
              <span className="label-caps text-cyan">Step 07 · Experiment Output</span>
              <h3 className="font-display text-xl font-bold text-white mt-1">
                Comparative Orchestration Results
              </h3>
            </div>
            <button onClick={reset} className="btn-secondary text-xs">
              <RotateCcw className="w-3.5 h-3.5" /> Start New Run
            </button>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="p-4 rounded-2xl bg-black/40 border border-white/[0.06]">
              <span className="label-caps text-slate-400">Avg Wait Time</span>
              <p className="text-2xl font-bold font-mono text-cyan mt-1">
                {experimentResult.average_waiting_time}
              </p>
            </div>
            <div className="p-4 rounded-2xl bg-black/40 border border-white/[0.06]">
              <span className="label-caps text-slate-400">Bed Utilization</span>
              <p className="text-2xl font-bold font-mono text-emerald mt-1">
                {experimentResult.bed_utilization}
              </p>
            </div>
            <div className="p-4 rounded-2xl bg-black/40 border border-white/[0.06]">
              <span className="label-caps text-slate-400">Conflict Resolution</span>
              <p className="text-2xl font-bold font-mono text-white mt-1">
                {experimentResult.conflict_resolution_rate}
              </p>
            </div>
            <div className="p-4 rounded-2xl bg-black/40 border border-white/[0.06]">
              <span className="label-caps text-slate-400">Safety Violations</span>
              <p className="text-2xl font-bold font-mono text-emerald mt-1">
                {experimentResult.safety_violation_rate || "0.0%"}
              </p>
            </div>
          </div>
        </motion.section>
      )}
    </div>
  );
}
