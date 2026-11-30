import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { KeyRound, CheckCircle2, ArrowLeft } from "lucide-react";
import { motion } from "framer-motion";
import { resetPassword } from "../api/auth";

export default function ResetPassword() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const [token, setToken] = useState(params.get("token") || "");
  const [newPassword, setNewPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [mismatch, setMismatch] = useState(false);

  const mutation = useMutation({ mutationFn: resetPassword });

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
              <span className="label-caps text-cyan">Security Verification</span>
            </div>

            <div className="mb-6">
              <h1 className="font-display font-extrabold text-2xl text-ink">Set New Password</h1>
              <p className="text-xs text-muted mt-1">
                Enter your reset token and define a new secure password.
              </p>
            </div>

            <form
              className="space-y-4"
              onSubmit={(e) => {
                e.preventDefault();
                if (newPassword !== confirm) {
                  setMismatch(true);
                  return;
                }
                setMismatch(false);
                mutation.mutate(
                  { reset_token: token, new_password: newPassword },
                  { onSuccess: () => setTimeout(() => navigate("/login"), 1800) }
                );
              }}
            >
              <div className="space-y-1.5">
                <label className="label-caps">Reset Token</label>
                <input
                  className="field font-mono text-xs"
                  value={token}
                  onChange={(e) => setToken(e.target.value)}
                  required
                />
              </div>

              <div className="space-y-1.5">
                <label className="label-caps">New Password (min 8 characters)</label>
                <input
                  type="password"
                  minLength={8}
                  className="field"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  required
                />
              </div>

              <div className="space-y-1.5">
                <label className="label-caps">Confirm New Password</label>
                <input
                  type="password"
                  minLength={8}
                  className="field"
                  value={confirm}
                  onChange={(e) => setConfirm(e.target.value)}
                  required
                />
              </div>

              {mismatch && (
                <p className="text-critical text-xs font-semibold">Passwords do not match.</p>
              )}

              {mutation.isError && (
                <p className="text-critical text-xs font-semibold">
                  Reset token is invalid, expired, or already used.
                </p>
              )}

              <div className="pt-2">
                <button
                  type="submit"
                  disabled={mutation.isPending}
                  className="btn-primary w-full py-3 text-sm"
                >
                  {mutation.isPending ? "Updating Password…" : "Update Password"}
                </button>
              </div>
            </form>
          </div>
        ) : (
          <div className="text-center py-4 space-y-3">
            <div
              className="w-16 h-16 rounded-2xl flex items-center justify-center mx-auto"
              style={{ background: "rgba(16,185,129,0.12)", border: "1px solid rgba(16,185,129,0.25)" }}
            >
              <CheckCircle2 className="w-8 h-8 text-success" />
            </div>
            <h2 className="font-display text-xl font-bold text-ink">Password Updated</h2>
            <p className="text-xs text-muted">
              All previous sessions were invalidated. Redirecting to login…
            </p>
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
