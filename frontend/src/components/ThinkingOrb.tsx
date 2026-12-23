import { useEffect, useRef } from "react";
import { cssVar } from "../lib/route";

const DOTS = 40;

interface Dot {
  radius: number; // 0..1 of the orb radius
  phase: number;
  speed: number; // radians per second
  size: number; // 0..1 scale
}

// Deterministic so the still frame (reduced motion) is stable between renders.
function makeDots(): Dot[] {
  let s = 20240611;
  const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  return Array.from({ length: DOTS }, (_, i) => ({
    radius: 0.28 + 0.62 * Math.sqrt(rnd()),
    phase: (i / DOTS) * Math.PI * 2 + rnd(),
    speed: (0.7 + rnd() * 1.5) * (i % 5 === 0 ? -1 : 1),
    size: 0.5 + rnd() * 0.5,
  }));
}

/** About 40 cyan dots orbiting inside a circle. Canvas 2D, capped at 60 fps, paused when the tab is hidden. */
export default function ThinkingOrb({ size = 28 }: { size?: number }) {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = size * dpr;
    canvas.height = size * dpr;
    ctx.scale(dpr, dpr);

    const accent = cssVar("--accent");
    const dots = makeDots();
    const R = size / 2 - 1;
    const cx = size / 2;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    const draw = (t: number) => {
      ctx.clearRect(0, 0, size, size);
      ctx.globalAlpha = 0.45;
      ctx.strokeStyle = accent;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.arc(cx, cx, R, 0, Math.PI * 2);
      ctx.stroke();
      ctx.fillStyle = accent;
      for (const d of dots) {
        const a = d.phase + d.speed * t;
        const r = d.radius * (R - 1.5);
        ctx.globalAlpha = 0.45 + 0.55 * d.size;
        ctx.beginPath();
        ctx.arc(cx + Math.cos(a) * r, cx + Math.sin(a) * r, 0.7 + d.size * (size / 28) * 1.0, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
    };

    if (reduce) {
      draw(1.2);
      return;
    }

    let raf = 0;
    let last = 0;
    const loop = (ms: number) => {
      raf = requestAnimationFrame(loop);
      if (ms - last < 1000 / 60 - 1) return;
      last = ms;
      draw(ms / 1000);
    };
    const onVisibility = () => {
      cancelAnimationFrame(raf);
      if (!document.hidden) raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      cancelAnimationFrame(raf);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, [size]);

  return <canvas ref={ref} className="orb" style={{ width: size, height: size }} aria-hidden="true" />;
}
