import { Activity, Cpu } from "lucide-react";

export default function Logo({
  size = "normal",
  iconOnly = false,
}: {
  size?: "small" | "normal" | "large";
  iconOnly?: boolean;
}) {
  const iconSz = { small: "w-7 h-7", normal: "w-8 h-8", large: "w-10 h-10" }[size];
  const textSz = { small: "text-sm", normal: "text-base", large: "text-xl" }[size];
  const subSz = { small: "text-[8px]", normal: "text-[9px]", large: "text-[10px]" }[size];

  return (
    <div className="flex items-center gap-2.5 select-none cursor-pointer" role="banner">
      {/* Icon mark */}
      <div
        className={`${iconSz} relative rounded-xl bg-gradient-to-br from-cyan-500/20 via-cyan/10 to-violet/20 border border-cyan/20 flex items-center justify-center flex-shrink-0`}
        style={{ boxShadow: "0 0 20px rgba(34,211,238,0.12)" }}
      >
        <div className="absolute inset-0 rounded-xl bg-gradient-to-br from-cyan/5 to-violet/5" />
        <Activity className="w-4 h-4 text-cyan relative z-10" strokeWidth={2.5} />
        <Cpu className="w-2.5 h-2.5 text-violet/70 absolute bottom-1 right-1" strokeWidth={2} />
      </div>

      {/* Wordmark */}
      {!iconOnly && (
        <div>
          <div
            className={`font-display font-extrabold tracking-tight leading-none ${textSz} text-ink`}
          >
            MediOrchestr
            <span
              className="bg-gradient-to-r from-cyan to-blue bg-clip-text"
              style={{ WebkitTextFillColor: "transparent" }}
            >
              AI
            </span>
          </div>
          <div className={`${subSz} font-bold uppercase tracking-widest text-muted mt-0.5`}>
            Hospital AI Platform
          </div>
        </div>
      )}
    </div>
  );
}
