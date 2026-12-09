import { motion } from "motion/react";
import { Logo } from "./Logo";

export function FullScreenLoader() {
  return (
    <div className="grid min-h-dvh place-items-center" role="status" aria-live="polite">
      <motion.div
        animate={{ opacity: [0.4, 1, 0.4], scale: [0.98, 1.02, 0.98] }}
        transition={{ duration: 1.8, repeat: Infinity, ease: "easeInOut" }}
      >
        <Logo className="scale-150" />
      </motion.div>
    </div>
  );
}
