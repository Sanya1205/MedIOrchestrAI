import { useState } from "react";
import { Link } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { Mail, Building2, MailCheck, ArrowLeft, KeyRound } from "lucide-react";
import { motion } from "framer-motion";
import { forgotPassword } from "../api/auth";

export default function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [hospitalCode, setHospitalCode] = useState("");
  const [devToken, setDevToken] = useState<string | null>(null);

  const mutation = useMutation({
    mutationFn: forgotPassword,
    onSuccess: (data) => {
      if (data.dev_reset_token) setDevToken(data.dev_reset_token);
    },
  });

  return (
    <div className="min-h-screen flex items-center justify-center p-6" style={{ background: "#05070A", color: "#F4F7FA" }}>
      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-[440px] p-8 sm:p-10 rounded-2xl"
        style={{
          background: "rgba(17,22,29,0.8)",
          border: "1px solid rgba(255,255,255,0.08)",
          backdropFilter: "blur(20px)",
          boxShadow: "0 24px 60px rgba(0,0,0,0.6)",
        }}
      >
        {!mutation.isSuccess ? (
          <div>
            <div className="flex items-center gap-2 mb-4">
              <div
                className="w-8 h-8 rounded-xl flex items-center justify-center"
                style={{ background: "rgba(34,211,238,0.1)", border: "1px solid rgba(34,211,238,0.25)" }}
              >
                <KeyRound className="w-4 h-4 text-cyan" />
              </div>
              <span className="label-caps text-cyan">Account Recovery</span>
            </div>

            <div className="mb-6">
              <h2 className="font-display font-extrabold text-2xl text-ink">Reset Your Password</h2>
              <p className="text-xs text-muted mt-1">
                Enter your registered work email and Organization ID to receive recovery instructions.
              </p>
            </div>

            <form
              className="space-y-4"
              onSubmit={(e) => {
                e.preventDefault();
                mutation.mutate({ email, hospital_code: hospitalCode });
              }}
            >
              <div className="space-y-1.5">
                <label className="label-caps">Work Email</label>
                <div className="relative">
                  <Mail className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-muted" />
                  <input
                    type="email"
                    className="field !pl-10"
                    placeholder="doctor@hospital.org"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                  />
                </div>
              </div>

              <div className="space-y-1.5">
                <label className="label-caps">Organization ID</label>
                <div className="relative">
                  <Building2 className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-muted" />
                  <input
                    className="field !pl-10 font-mono"
                    placeholder="HOSP-8472"
                    value={hospitalCode}
                    onChange={(e) => setHospitalCode(e.target.value)}
                    required
                  />
                </div>
              </div>

              <div className="pt-2">
                <button
                  type="submit"
                  disabled={mutation.isPending}
                  className="btn-primary w-full py-3 text-sm"
                >
                  {mutation.isPending ? "Sending Link…" : "Send Reset Link"}
                </button>
              </div>
            </form>
          </div>
        ) : (
          <div className="text-center py-2 space-y-4">
            <div
              className="w-16 h-16 rounded-2xl flex items-center justify-center mx-auto"
              style={{ background: "rgba(34,211,238,0.1)", border: "1px solid rgba(34,211,238,0.25)" }}
            >
              <MailCheck className="w-8 h-8 text-cyan" />
            </div>
            <div>
              <h2 className="font-display text-xl font-bold text-ink">Check Your Inbox</h2>
              <p className="text-xs text-muted mt-1 leading-relaxed">
                If an account matches your email and organization ID, password recovery instructions were dispatched.
              </p>
            </div>

            {devToken && (
              <div
                className="text-left p-3.5 rounded-xl text-xs space-y-1.5"
                style={{ background: "rgba(245,158,11,0.06)", border: "1px solid rgba(245,158,11,0.2)" }}
              >
                <p className="label-caps text-warning text-[10px]">Development Fast-Track Link</p>
                <Link
                  to={`/reset-password?token=${encodeURIComponent(devToken)}`}
                  className="text-cyan font-mono text-[11px] underline block truncate"
                >
                  Click to proceed to password reset →
                </Link>
              </div>
            )}
          </div>
        )}

        <p className="mt-6 text-center text-xs" style={{ color: "#8B96A5" }}>
          <Link to="/login" className="text-cyan hover:underline flex items-center justify-center gap-1.5">
            <ArrowLeft className="w-3.5 h-3.5" /> Back to Sign In
          </Link>
        </p>
      </motion.div>
    </div>
  );
}
