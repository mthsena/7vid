import { Clapperboard, Plus, Search } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useDeferredValue, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useSearchParams } from "react-router";
import { GlassCard } from "@/components/GlassCard";
import { StatusBadge } from "@/components/StatusBadge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import type { Video, VideoStatus } from "@/lib/api";
import { useProjects, useVideos } from "@/lib/queries";

const STATUSES: VideoStatus[] = ["draft", "queued", "processing", "awaiting_approval", "completed", "failed"];
const ALL = "all";
const TOTAL_STEPS = 13;
const RATIO: Record<string, string> = { "9:16": "aspect-[9/16] w-10", "1:1": "aspect-square w-14", "16:9": "aspect-video w-20" };

function VideoRow({ v, project }: { v: Video; project?: string }) {
  const { t, i18n } = useTranslation();
  const ratio = String(v.brief.aspect_ratio ?? "16:9");
  const stepIndex = v.current_step ? Object.keys(t("steps", { returnObjects: true }) as object).indexOf(v.current_step) : -1;
  const progress = v.status === "completed" ? 100 : stepIndex > 0 ? (stepIndex / TOTAL_STEPS) * 100 : 0;
  return (
    <motion.li layout initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, scale: 0.98 }}>
      <Link to={`/app/videos/${v.id}`} className="group block rounded-2xl focus-visible:outline-2 focus-visible:outline-ring">
        <GlassCard className="flex items-center gap-4 p-4 transition-colors group-hover:bg-white/[0.07]">
          <div className="grid h-14 w-20 shrink-0 place-items-center">
            <div className={`${RATIO[ratio] ?? RATIO["16:9"]} max-h-14 rounded-md bg-[linear-gradient(135deg,#7c3aed66,#0ea5e933)] ring-1 ring-white/15`} />
          </div>
          <div className="min-w-0 flex-1">
            <p className="truncate font-medium">{v.title}</p>
            <p className="truncate text-xs text-muted-foreground">
              {project} · {t("videos.createdAt", { date: new Date(v.created_at).toLocaleDateString(i18n.language) })}
            </p>
            {(v.status === "processing" || v.status === "queued") && <Progress value={progress} className="mt-2 h-1 max-w-64" aria-label={t("videos.progress")} />}
          </div>
          <StatusBadge status={v.status} className="hidden sm:inline-flex" />
          <span className="hidden w-24 text-right text-sm tabular text-muted-foreground md:block">
            {v.spent_credits.toLocaleString()} <span className="text-xs">{t("common.credits")}</span>
          </span>
        </GlassCard>
      </Link>
    </motion.li>
  );
}

export default function Videos() {
  const { t } = useTranslation();
  const [params, setParams] = useSearchParams();
  const [q, setQ] = useState("");
  const query = useDeferredValue(q);
  const project = params.get("project") ?? ALL;
  const status = params.get("status") ?? ALL;
  const projects = useProjects();
  const videos = useVideos({ project_id: project === ALL ? undefined : project, status: status === ALL ? undefined : status, q: query || undefined });
  const names = Object.fromEntries(projects.data?.map((p) => [p.id, p.name]) ?? []);
  const setParam = (k: string) => (v: string) => {
    const next = new URLSearchParams(params);
    if (v === ALL) next.delete(k);
    else next.set(k, v);
    setParams(next, { replace: true });
  };

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold sm:text-4xl">{t("videos.title")}</h1>
          <p className="mt-1 text-muted-foreground">{t("videos.subtitle")}</p>
        </div>
        <Button asChild>
          <Link to="/app/videos/new">
            <Plus className="size-4" /> {t("nav.create")}
          </Link>
        </Button>
      </div>

      <div className="flex flex-col gap-3 sm:flex-row">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" aria-hidden />
          <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("videos.search")} aria-label={t("videos.search")} className="pl-9" />
        </div>
        <Select value={project} onValueChange={setParam("project")}>
          <SelectTrigger className="sm:w-52" aria-label={t("create.project")}>
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>{t("videos.allProjects")}</SelectItem>
            {projects.data?.map((p) => (
              <SelectItem key={p.id} value={p.id}>
                {p.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Select value={status} onValueChange={setParam("status")}>
          <SelectTrigger className="sm:w-52" aria-label="Status">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>{t("videos.allStatus")}</SelectItem>
            {STATUSES.map((s) => (
              <SelectItem key={s} value={s}>
                {t(`status.${s}`)}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {videos.isPending ? (
        <div className="flex flex-col gap-3">
          {Array.from({ length: 5 }, (_, i) => (
            <Skeleton key={i} className="h-22 rounded-2xl bg-white/5" />
          ))}
        </div>
      ) : videos.data?.items.length ? (
        <ul className="flex flex-col gap-3">
          <AnimatePresence initial={false}>
            {videos.data.items.map((v) => (
              <VideoRow key={v.id} v={v} project={names[v.project_id]} />
            ))}
          </AnimatePresence>
        </ul>
      ) : (
        <GlassCard className="flex flex-col items-center gap-4 py-16 text-center">
          <Clapperboard className="size-10 text-muted-foreground" aria-hidden />
          <p className="text-muted-foreground">{t("videos.empty")}</p>
          <Button asChild variant="outline">
            <Link to="/app/videos/new">{t("nav.create")}</Link>
          </Button>
        </GlassCard>
      )}
    </div>
  );
}
