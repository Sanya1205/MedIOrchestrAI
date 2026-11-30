import { Link } from "react-router-dom";
import { ShieldAlert, ArrowLeft } from "lucide-react";
import { motion } from "framer-motion";

export default function Forbidden() {
  return (
    <div className="min-h-screen flex items-center justify-center p-6" style={{ background: "#05070A", color: "#F4F7FA" }}>
      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        className="max-w-md w-full p-8 rounded-2xl text-center space-y-5"
        style={{
          background: "rgba(17,22,29,0.8)",
          border: "1px solid rgba(239,68,68,0.25)",
          backdropFilter: "blur(20px)",
        }}
      >
        <div
          className="w-16 h-16 rounded-2xl flex items-center justify-center mx-auto"
          style={{ background: "rgba(239,68,68,0.1)", border: "1px solid rgba(239,68,68,0.25)" }}
        >
          <ShieldAlert className="w-8 h-8 text-critical" />
        </div>
        <div>
          <span className="label-caps text-critical">403 Restricted</span>
          <h1 className="font-display font-extrabold text-2xl text-ink mt-1">Access Restricted</h1>
          <p className="text-xs text-muted mt-2 leading-relaxed">
            Your assigned hospital role does not possess the requisite clearance to access this module.
          </p>
        </div>
        <div className="pt-2">
          <Link to="/dashboard" className="btn-primary w-full py-2.5 text-xs">
            <ArrowLeft className="w-3.5 h-3.5" /> Return to AI Command Center
          </Link>
        </div>
      </motion.div>
    </div>
  );
}
