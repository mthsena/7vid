import { ArrowLeft, Check, Coins, Download, Loader2, Lock, PauseCircle, RotateCcw, Sparkles, Trash2, TriangleAlert } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useParams } from "react-router";
import { toast } from "sonner";
import { GlassCard } from "@/components/GlassCard";
import { StatusBadge } from "@/components/StatusBadge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogClose, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError, type Step, type VideoDetail as VD } from "@/lib/api";
import { useVideo, useVideoMutations } from "@/lib/queries";
import { cn } from "@/lib/utils";

const fail = (t: (k: string) => string) => (e: unknown) => toast.error(e instanceof ApiError ? e.message : t("common.errorTitle"));

function StepItem({ s, i }: { s: Step; i: number }) {
  const { t } = useTranslation();
  const Icon = s.status === "done" ? Check : s.status === "running" ? Loader2 : s.status === "failed" ? TriangleAlert : s.gate ? Lock : null;
  return (
    <motion.li
      initial={{ opacity: 0, x: -8 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: i * 0.03 }}
      className="relative flex items-center gap-3 py-2 pl-1"
    >
      <span
        className={cn(
          "relative z-10 grid size-7 shrink-0 place-items-center rounded-full border text-xs",
          s.status === "done" && "border-success/40 bg-success/15 text-success",
          s.status === "running" && "border-brand bg-brand/25 text-brand-accent shadow-[0_0_20px_-2px_rgba(139,92,246,0.8)]",
          s.status === "failed" && "border-destructive/50 bg-destructive/15 text-destructive",
          s.status === "pending" && "border-white/15 bg-background text-muted-foreground",
        )}
      >
        {Icon ? <Icon className={cn("size-3.5", s.status === "running" && "animate-spin")} aria-hidden /> : i + 1}
      </span>
      <span className={cn("flex-1 text-sm", s.status === "pending" && "text-muted-foreground")}>{t(`steps.${s.name}`)}</span>
      {s.cost_credits > 0 && <span className="text-xs tabular text-muted-foreground">{s.cost_credits.toLocaleString()}</span>}
    </motion.li>
  );
}

/** Tela de espera: o cliente pode sair; o aviso chega quando terminar. */
function Generating({ v }: { v: VD }) {
  const { t } = useTranslation();
  return (
    <GlassCard className="flex flex-col items-center gap-5 px-6 py-12 text-center">
      <div className="relative size-24" aria-hidden>
        <motion.div className="absolute inset-0 rounded-full border-2 border-brand/30 border-t-brand" animate={{ rotate: 360 }} transition={{ repeat: Infinity, duration: 1.2, ease: "linear" }} />
        <motion.div className="absolute inset-3 rounded-full border-2 border-sky-500/20 border-b-sky-500" animate={{ rotate: -360 }} transition={{ repeat: Infinity, duration: 1.8, ease: "linear" }} />
        <motion.div className="absolute inset-7 rounded-full bg-brand/40 blur-md" animate={{ scale: [0.8, 1.15, 0.8] }} transition={{ repeat: Infinity, duration: 2 }} />
      </div>
      <div role="status" aria-live="polite">
        <p className="text-xl font-semibold">{t("status.processing")}</p>
        <AnimatePresence mode="wait">
          <motion.p key={v.current_step} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -6 }} className="mt-1 text-brand-accent">
            {v.current_step ? t(`steps.${v.current_step}`) : t("status.queued")}
          </motion.p>
        </AnimatePresence>
      </div>
      <p className="max-w-md text-sm text-muted-foreground">{t("videos.generating")}</p>
    </GlassCard>
  );
}

function Approval({ v }: { v: VD }) {
  const { t } = useTranslation();
  const m = useVideoMutations();
  const stage = v.pending_approval!;
  const key = stage === "script" ? "Script" : "Storyboard";
  return (
    <GlassCard className="p-6 ring-1 ring-warning/40">
      <div className="flex items-start gap-3">
        <PauseCircle className="mt-0.5 size-6 shrink-0 text-warning" aria-hidden />
        <div className="flex-1">
          <h2 className="text-lg font-semibold">{t(`videos.approve${key}Title`)}</h2>
          <p className="mt-1 text-sm text-muted-foreground">{t(`videos.approve${key}Text`)}</p>
          {stage === "script" && v.estimate_credits != null && (
            <div className="mt-4 rounded-xl border border-white/10 bg-white/[0.03] p-4">
              <p className="text-xs uppercase tracking-wider text-muted-foreground">{t("videos.estimate")}</p>
              <p className="mt-1 flex items-baseline gap-2 font-heading text-3xl font-bold tabular">
                ≈ {v.estimate_credits.toLocaleString()} <span className="text-base font-normal text-muted-foreground">{t("common.credits")}</span>
              </p>
              <p className="mt-2 text-xs text-muted-foreground">{t("videos.approxNote")}</p>
            </div>
          )}
          <Button className="mt-5" disabled={m.approve.isPending} onClick={() => m.approve.mutate({ id: v.id, stage }, { onError: fail(t) })}>
            {m.approve.isPending ? <Loader2 className="size-4 animate-spin" /> : <Check className="size-4" />} {t("videos.approve")}
          </Button>
        </div>
      </div>
    </GlassCard>
  );
}

export default function VideoDetail() {
  const { t, i18n } = useTranslation();
  const { id = "" } = useParams();
  const navigate = useNavigate();
  const video = useVideo(id);
  const m = useVideoMutations();
  const v = video.data;

  if (video.isError)
    return (
      <GlassCard className="py-16 text-center">
        <p>{video.error instanceof ApiError ? video.error.message : t("common.errorTitle")}</p>
        <Button asChild variant="link">
          <Link to="/app/videos">{t("common.back")}</Link>
        </Button>
      </GlassCard>
    );
  if (!v) return <Skeleton className="h-96 rounded-2xl bg-white/5" />;

  const b = v.effective_brief as Record<string, unknown>;
  const summary = [
    ["create.aspect_ratio", String(b.aspect_ratio ?? "")],
    ["create.resolution", t(`options.resolution.${String(b.resolution)}`, { defaultValue: String(b.resolution ?? "") })],
    ["create.language", t(`options.language.${String(b.language)}`, { defaultValue: String(b.language ?? "") })],
    ["create.visual_style", t(`options.visual_style.${String(b.visual_style)}`, { defaultValue: String(b.visual_style ?? "") })],
  ];

  return (
    <div className="flex flex-col gap-6">
      <Link to="/app/videos" className="inline-flex w-fit items-center gap-1 text-sm text-muted-foreground hover:text-foreground">
        <ArrowLeft className="size-4" /> {t("nav.videos")}
      </Link>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <h1 className="text-2xl font-bold sm:text-3xl">{v.title}</h1>
          <p className="mt-1 text-sm text-muted-foreground">{t("videos.createdAt", { date: new Date(v.created_at).toLocaleString(i18n.language) })}</p>
        </div>
        <StatusBadge status={v.status} className="text-sm" />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="flex flex-col gap-6 lg:col-span-2">
          {(v.status === "processing" || v.status === "queued") && <Generating v={v} />}
          {v.status === "awaiting_approval" && v.pending_approval && <Approval v={v} />}
          {v.status === "failed" && (
            <GlassCard className="p-6 ring-1 ring-destructive/40">
              <div className="flex items-start gap-3">
                <TriangleAlert className="mt-0.5 size-6 shrink-0 text-destructive" aria-hidden />
                <div>
                  <h2 className="text-lg font-semibold">{t("videos.failedTitle")}</h2>
                  <p className="mt-1 text-sm text-muted-foreground">{t("videos.failedText")}</p>
                  {v.error_code && <p className="mt-2 font-mono text-xs text-muted-foreground">{v.error_code}</p>}
                  <Button className="mt-5" disabled={m.retry.isPending} onClick={() => m.retry.mutate(v.id, { onError: fail(t) })}>
                    <RotateCcw className="size-4" /> {t("videos.resume")}
                  </Button>
                </div>
              </div>
            </GlassCard>
          )}
          {v.status === "draft" && (
            <GlassCard className="flex flex-col items-start gap-4 p-6">
              <p className="text-muted-foreground">{t("create.subtitle")}</p>
              <Button size="lg" disabled={m.generate.isPending} onClick={() => m.generate.mutate(v.id, { onError: fail(t) })}>
                <Sparkles className="size-4" /> {t("videos.send")}
              </Button>
            </GlassCard>
          )}
          {v.status === "completed" && (
            <GlassCard className="p-6">
              <h2 className="mb-4 text-lg font-semibold">{t("videos.outputs")}</h2>
              <ul className="grid gap-3 sm:grid-cols-2">
                {Object.entries(v.outputs).map(([kind, url]) => (
                  <li key={kind}>
                    <a href={url} download className="flex items-center justify-between rounded-xl border border-white/10 bg-white/[0.03] p-4 hover:border-brand/50">
                      <span className="text-sm font-medium capitalize">{kind}</span>
                      <Download className="size-4 text-brand-accent" aria-label={t("videos.download")} />
                    </a>
                  </li>
                ))}
              </ul>
            </GlassCard>
          )}

          <GlassCard className="p-6">
            <h2 className="mb-4 text-lg font-semibold">{t("videos.settings")}</h2>
            <dl className="grid grid-cols-2 gap-4 sm:grid-cols-4">
              {summary.map(([k, value]) => (
                <div key={k}>
                  <dt className="text-xs text-muted-foreground">{t(k)}</dt>
                  <dd className="mt-0.5 text-sm">{value}</dd>
                </div>
              ))}
            </dl>
            <dl className="mt-5 flex flex-col gap-3 border-t border-white/5 pt-5 text-sm">
              {(["theme", "audience", "purpose"] as const).map((k) => (
                <div key={k}>
                  <dt className="text-xs text-muted-foreground">{t(`create.${k}`)}</dt>
                  <dd>{String(v.brief[k])}</dd>
                </div>
              ))}
            </dl>
          </GlassCard>
        </div>

        <div className="flex flex-col gap-6">
          <GlassCard className="p-5">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <p className="text-xs text-muted-foreground">{t("videos.estimate")}</p>
                <p className="font-heading text-xl font-bold tabular">{v.estimate_credits != null ? `≈ ${v.estimate_credits.toLocaleString()}` : "—"}</p>
              </div>
              <div>
                <p className="text-xs text-muted-foreground">{t("videos.spent")}</p>
                <p className="flex items-center gap-1 font-heading text-xl font-bold tabular">
                  <Coins className="size-4 text-brand-accent" aria-hidden /> {v.spent_credits.toLocaleString()}
                </p>
              </div>
            </div>
          </GlassCard>
          <GlassCard className="p-5">
            <h2 className="mb-2 text-base font-semibold">{t("videos.progress")}</h2>
            <ol className="relative before:absolute before:bottom-4 before:left-[17px] before:top-4 before:w-px before:bg-white/10">
              {v.steps.map((s, i) => (
                <StepItem key={s.name} s={s} i={i} />
              ))}
            </ol>
          </GlassCard>
          <Dialog>
            <DialogTrigger asChild>
              <Button variant="ghost" className="text-destructive hover:text-destructive">
                <Trash2 className="size-4" /> {t("videos.deleteVideo")}
              </Button>
            </DialogTrigger>
            <DialogContent className="glass-strong">
              <DialogHeader>
                <DialogTitle>{t("videos.deleteVideo")}</DialogTitle>
                <DialogDescription>{t("common.confirmDelete")}</DialogDescription>
              </DialogHeader>
              <DialogFooter>
                <DialogClose asChild>
                  <Button variant="ghost">{t("common.cancel")}</Button>
                </DialogClose>
                <Button
                  variant="destructive"
                  onClick={() => m.remove.mutate(v.id, { onSuccess: () => navigate("/app/videos", { replace: true }), onError: fail(t) })}
                >
                  {t("common.delete")}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </div>
      </div>
    </div>
  );
}
