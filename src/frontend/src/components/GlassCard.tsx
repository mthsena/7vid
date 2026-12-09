import { motion, useMotionTemplate, useMotionValue, useSpring, useTransform } from "motion/react";
import type { ComponentProps, MouseEvent, ReactNode } from "react";
import { cn } from "@/lib/utils";

/** Painel de vidro. Com `tilt`, inclina em 3D seguindo o ponteiro e acende um brilho onde o ponteiro está. */
export function GlassCard({
  className,
  tilt = false,
  children,
  ...props
}: ComponentProps<typeof motion.div> & { tilt?: boolean }) {
  const x = useMotionValue(0.5);
  const y = useMotionValue(0.5);
  const rx = useSpring(useTransform(y, [0, 1], [7, -7]), { stiffness: 180, damping: 18 });
  const ry = useSpring(useTransform(x, [0, 1], [-9, 9]), { stiffness: 180, damping: 18 });
  const gx = useTransform(x, (v) => `${v * 100}%`);
  const gy = useTransform(y, (v) => `${v * 100}%`);
  const glow = useMotionTemplate`radial-gradient(420px circle at ${gx} ${gy}, rgba(139,92,246,0.22), transparent 60%)`;
  const move = (e: MouseEvent<HTMLDivElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    x.set((e.clientX - r.left) / r.width);
    y.set((e.clientY - r.top) / r.height);
  };
  const reset = () => {
    x.set(0.5);
    y.set(0.5);
  };
  return (
    <motion.div
      {...props}
      onMouseMove={tilt ? move : undefined}
      onMouseLeave={tilt ? reset : undefined}
      style={tilt ? { rotateX: rx, rotateY: ry, transformPerspective: 900, ...props.style } : props.style}
      className={cn("glass relative overflow-hidden rounded-2xl", className)}
    >
      {tilt && <motion.div aria-hidden className="pointer-events-none absolute inset-0" style={{ background: glow }} />}
      <div className="relative">{children as ReactNode}</div>
    </motion.div>
  );
}
