import { Link } from "react-router-dom";
import { Compass, ArrowLeft } from "lucide-react";
import { motion } from "framer-motion";

export default function NotFound() {
  return (
    <div className="min-h-screen flex items-center justify-center p-6" style={{ background: "#05070A", color: "#F4F7FA" }}>
      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        className="max-w-md w-full p-8 rounded-2xl text-center space-y-5"
        style={{
          background: "rgba(17,22,29,0.8)",
          border: "1px solid rgba(255,255,255,0.08)",
          backdropFilter: "blur(20px)",
        }}
      >
        <div
          className="w-16 h-16 rounded-2xl flex items-center justify-center mx-auto"
          style={{ background: "rgba(34,211,238,0.1)", border: "1px solid rgba(34,211,238,0.25)" }}
        >
          <Compass className="w-8 h-8 text-cyan" />
        </div>
        <div>
          <span className="font-mono text-4xl font-extrabold text-cyan block mb-1">404</span>
          <h1 className="font-display font-extrabold text-2xl text-ink">Coordinate Not Found</h1>
          <p className="text-xs text-muted mt-2 leading-relaxed">
            The requested resource or intelligence route does not exist in the active orchestration topology.
          </p>
        </div>
        <div className="pt-2">
          <Link to="/" className="btn-primary w-full py-2.5 text-xs">
            <ArrowLeft className="w-3.5 h-3.5" /> Return to Platform
          </Link>
        </div>
      </motion.div>
    </div>
  );
}
