import { CheckCircle2, CircleDashed, Clock, Loader2, PauseCircle, TriangleAlert } from "lucide-react";
import { useTranslation } from "react-i18next";
import type { VideoStatus } from "@/lib/api";
import { cn } from "@/lib/utils";

const STYLE: Record<VideoStatus, { icon: typeof Clock; className: string }> = {
  draft: { icon: CircleDashed, className: "text-muted-foreground bg-white/5" },
  queued: { icon: Clock, className: "text-info bg-info/10" },
  processing: { icon: Loader2, className: "text-brand-accent bg-brand/15" },
  awaiting_approval: { icon: PauseCircle, className: "text-warning bg-warning/10" },
  completed: { icon: CheckCircle2, className: "text-success bg-success/10" },
  failed: { icon: TriangleAlert, className: "text-destructive bg-destructive/10" },
};

/** Status sempre com ícone e texto, nunca só cor. */
export function StatusBadge({ status, className }: { status: VideoStatus; className?: string }) {
  const { t } = useTranslation();
  const { icon: Icon, className: tone } = STYLE[status];
  return (
    <span className={cn("inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium", tone, className)}>
      <Icon className={cn("size-3.5", status === "processing" && "animate-spin")} aria-hidden />
      {t(`status.${status}`)}
    </span>
  );
}
