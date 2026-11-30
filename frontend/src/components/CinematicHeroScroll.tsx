import { useRef, useEffect, useState, useCallback } from "react";
import { Link } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { motion } from "framer-motion";

const TOTAL_FRAMES = 240;

export default function CinematicHeroScroll() {
  const containerRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);

  const imagesRef = useRef<HTMLImageElement[]>([]);
  const currentFrameRef = useRef<number>(0);
  const targetFrameRef = useRef<number>(0);
  const [scrollProgress, setScrollProgress] = useState<number>(0);
  const [isLoaded, setIsLoaded] = useState<boolean>(false);

  // High-performance canvas draw (Cover aspect ratio, 0 blank space)
  const drawFrame = useCallback((frameIdx: number) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d", { alpha: false });
    if (!ctx) return;

    const w = window.innerWidth;
    const h = window.innerHeight;

    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w;
      canvas.height = h;
    }

    const images = imagesRef.current;
    if (!images.length) return;

    let img = images[frameIdx];
    // Fallback to nearest loaded image if specific frame isn't ready
    if (!img || !img.complete || img.naturalWidth === 0) {
      for (let offset = 1; offset < 30; offset++) {
        const prev = images[frameIdx - offset];
        if (prev && prev.complete && prev.naturalWidth > 0) {
          img = prev;
          break;
        }
        const next = images[frameIdx + offset];
        if (next && next.complete && next.naturalWidth > 0) {
          img = next;
          break;
        }
      }
    }

    if (!img || !img.complete || img.naturalWidth === 0) return;

    const imgW = img.naturalWidth;
    const imgH = img.naturalHeight;
    const hRatio = w / imgW;
    const vRatio = h / imgH;
    const ratio = Math.max(hRatio, vRatio);
    const drawW = imgW * ratio;
    const drawH = imgH * ratio;
    const drawX = (w - drawW) / 2;
    const drawY = (h - drawH) / 2;

    ctx.drawImage(img, 0, 0, imgW, imgH, drawX, drawY, drawW, drawH);
  }, []);

  // Preload all 240 frames in memory
  useEffect(() => {
    let mounted = true;
    const loadedImages: HTMLImageElement[] = [];

    let loadedCount = 0;
    for (let i = 0; i < TOTAL_FRAMES; i++) {
      const img = new Image();
      img.src = `/frames/frame_${String(i).padStart(3, "0")}.webp`;
      img.onload = () => {
        if (!mounted) return;
        loadedCount++;
        if (i === 0) {
          drawFrame(0);
        }
        if (loadedCount >= 10) {
          setIsLoaded(true);
        }
      };
      loadedImages.push(img);
    }

    imagesRef.current = loadedImages;

    return () => {
      mounted = false;
    };
  }, [drawFrame]);

  // 60FPS / 120FPS Smooth Dampened Scroll Loop
  useEffect(() => {
    let rafId: number;

    const updateScroller = () => {
      if (containerRef.current) {
        const rect = containerRef.current.getBoundingClientRect();
        const totalScrollable = containerRef.current.offsetHeight - window.innerHeight;
        const currentScroll = -rect.top;
        const p = Math.min(1, Math.max(0, currentScroll / Math.max(1, totalScrollable)));

        setScrollProgress(p);

        targetFrameRef.current = Math.min(TOTAL_FRAMES - 1, Math.max(0, Math.floor(p * (TOTAL_FRAMES - 1))));

        // Smooth sub-frame lerp (interpolates at 60fps with zero lag)
        const current = currentFrameRef.current;
        const target = targetFrameRef.current;
        const diff = target - current;

        if (Math.abs(diff) > 0.01) {
          currentFrameRef.current = current + diff * 0.35;
        } else {
          currentFrameRef.current = target;
        }

        drawFrame(Math.round(currentFrameRef.current));
      }

      rafId = requestAnimationFrame(updateScroller);
    };

    rafId = requestAnimationFrame(updateScroller);

    return () => cancelAnimationFrame(rafId);
  }, [drawFrame]);

  // Window resize handler
  useEffect(() => {
    const onResize = () => drawFrame(Math.round(currentFrameRef.current));
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, [drawFrame]);

  // Text opacity: dissolves rapidly when scrolling begins
  const textOpacity = Math.max(0, 1 - scrollProgress * 7);
  const textVisible = textOpacity > 0.02;

  // True fixed pinning during video playback
  const isPinned = scrollProgress < 0.999;

  return (
    <div ref={containerRef} className="relative w-full h-[300vh] bg-[#080D1A]">
      {/* 
        Fullscreen Viewport:
        Fixed to screen during scroll runway (0% to 100%).
        Locks the canvas edge-to-edge so it NEVER scrolls away or leaves blank space.
      */}
      <div
        className={`${
          isPinned ? "fixed top-0 left-0" : "absolute bottom-0 left-0"
        } w-full h-screen overflow-hidden bg-[#080D1A] flex items-center justify-center z-0 pointer-events-none`}
      >
        {/* 60FPS High-DPI Edge-to-Edge Canvas (GPU Hardware Rendered) */}
        <canvas
          ref={canvasRef}
          className="absolute inset-0 w-full h-full object-cover select-none transition-opacity duration-300"
          style={{
            opacity: isLoaded ? 1 : 0.8,
            transform: "translateZ(0)",
            willChange: "transform",
          }}
        />

        {/* Ambient Dark Gradient Layer only when hero text is present */}
        <div
          className="absolute inset-0 pointer-events-none transition-opacity duration-300"
          style={{
            background: "radial-gradient(circle at center, rgba(8,13,26,0.2) 0%, rgba(8,13,26,0.65) 100%)",
            opacity: textOpacity,
          }}
        />

        {/* ── HERO OVERLAY (Only Sleek Name & Enter Button) ── */}
        {textVisible && (
          <div
            style={{
              opacity: textOpacity,
              transform: `translateY(-${(1 - textOpacity) * 30}px)`,
            }}
            className="relative z-20 max-w-4xl mx-auto px-6 text-center space-y-6 pt-6 pointer-events-auto"
          >
            {/* Sleek Refined Title */}
            <motion.h1
              initial={{ opacity: 0, scale: 0.96 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
              className="font-display font-extrabold tracking-tight text-white select-none drop-shadow-[0_0_35px_rgba(56,189,248,0.35)]"
              style={{ fontSize: "clamp(34px, 5.5vw, 68px)", letterSpacing: "-0.025em" }}
            >
              MediOrchestr
              <span
                style={{
                  background: "linear-gradient(135deg, #38BDF8 0%, #00F0FF 50%, #60A5FA 100%)",
                  WebkitBackgroundClip: "text",
                  WebkitTextFillColor: "transparent",
                }}
              >
                AI
              </span>
            </motion.h1>

            {/* Clean Action Button */}
            <motion.div
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: 0.15 }}
              className="pt-1 flex items-center justify-center"
            >
              <Link
                to="/login"
                className="btn-primary py-3.5 px-8 text-xs font-bold tracking-wider uppercase shadow-[0_0_25px_rgba(56,189,248,0.35)] hover:shadow-[0_0_40px_rgba(56,189,248,0.55)] transition-all"
              >
                <span>ENTER MEDIORCHESTRAI</span>
                <ArrowRight className="w-4 h-4" />
              </Link>
            </motion.div>
          </div>
        )}
      </div>
    </div>
  );
}
