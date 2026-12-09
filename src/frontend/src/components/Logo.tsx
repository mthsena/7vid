import { cn } from "@/lib/utils";

/** Wordmark provisório: “7” em roxo e “VID” em branco, Space Grotesk (logotipo vetorial final ainda pendente). */
export function Logo({ className, descriptor = false }: { className?: string; descriptor?: boolean }) {
  return (
    <span className={cn("inline-flex flex-col leading-none", className)}>
      <span className="font-heading text-2xl font-bold tracking-tight">
        <span className="text-brand drop-shadow-[0_0_18px_rgba(139,92,246,0.7)]">7</span>
        <span>VID</span>
      </span>
      {descriptor && (
        <span className="mt-1 text-[10px] font-medium tracking-[0.25em] text-muted-foreground">AI VIDEO PRODUCTION</span>
      )}
    </span>
  );
}
