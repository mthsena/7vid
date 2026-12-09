import { ArrowUpRight, Clapperboard, Coins, FolderKanban, Plus, Sparkles } from "lucide-react";
import { animate, motion, useInView, useMotionValue, useTransform } from "motion/react";
import { useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { Area, AreaChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { GlassCard } from "@/components/GlassCard";
import { StatusBadge } from "@/components/StatusBadge";
import { Skeleton } from "@/components/ui/skeleton";
import type { VideoStatus } from "@/lib/api";
import { useDashboard, useMe } from "@/lib/queries";

// Paleta validada no fundo escuro (#18181B): roxo da marca + ciano; status ficam com as cores de status, com ícone e texto.
const CREATED = "#8B5CF6";
const COMPLETED = "#0EA5E9";
const STATUSES: VideoStatus[] = ["processing", "awaiting_approval", "completed", "failed", "queued", "draft"];

/** Número que conta até o valor quando aparece na tela. */
function CountUp({ value }: { value: number }) {
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true });
  const mv = useMotionValue(0);
  const text = useTransform(mv, (v) => Math.round(v).toLocaleString());
  useEffect(() => {
    if (!inView) return;
    const c = animate(mv, value, { duration: 1.1, ease: [0.22, 1, 0.36, 1] });
    return () => c.stop();
  }, [inView, mv, value]);
  return <motion.span ref={ref}>{text}</motion.span>;
}

function Stat({ label, value, icon: Icon }: { label: string; value: number; icon: typeof Coins }) {
  return (
    <GlassCard className="p-5">
      <div className="flex items-center justify-between text-sm text-muted-foreground">
        {label}
        <Icon className="size-4" aria-hidden />
      </div>
      <p className="mt-3 font-heading text-3xl font-bold tabular">
        <CountUp value={value} />
      </p>
    </GlassCard>
  );
}

function ActionCard({ to, title, text, icon: Icon, primary }: { to: string; title: string; text: string; icon: typeof Plus; primary?: boolean }) {
  return (
    <Link to={to} className="group block focus-visible:outline-none">
      <GlassCard tilt whileTap={{ scale: 0.98 }} className={`h-full p-6 ${primary ? "ring-1 ring-brand/50" : ""}`}>
        {primary && <div aria-hidden className="absolute -right-16 -top-16 size-48 rounded-full bg-brand/30 blur-3xl" />}
        <div className="flex items-start justify-between">
          <span className={`grid size-12 place-items-center rounded-2xl ${primary ? "bg-brand text-white shadow-[0_0_30px_-4px_rgba(139,92,246,0.9)]" : "bg-white/10"}`}>
            <Icon className="size-6" />
          </span>
          <ArrowUpRight className="size-5 text-muted-foreground transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-foreground" />
        </div>
        <h2 className="mt-6 text-xl font-semibold">{title}</h2>
        <p className="mt-1 text-sm text-muted-foreground">{text}</p>
      </GlassCard>
    </Link>
  );
}

export default function Dashboard() {
  const { t, i18n } = useTranslation();
  const me = useMe();
  const dash = useDashboard();
  const d = dash.data;
  const fmtDay = (iso: string) => new Date(`${iso}T12:00:00`).toLocaleDateString(i18n.language, { day: "2-digit", month: "short" });
  const maxStatus = Math.max(1, ...Object.values(d?.by_status ?? {}));
  const maxProject = Math.max(1, ...(d?.by_project.map((p) => p.videos) ?? []));

  return (
    <div className="flex flex-col gap-8">
      <div>
        <h1 className="text-3xl font-bold sm:text-4xl">{t("dashboard.greeting", { name: me.data?.user.name.split(" ")[0] ?? "" })}</h1>
        <p className="mt-1 text-muted-foreground">{t("dashboard.subtitle")}</p>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        <ActionCard to="/app/videos/new" title={t("dashboard.createTitle")} text={t("dashboard.createText")} icon={Plus} primary />
        <ActionCard to="/app/videos" title={t("dashboard.manageTitle")} text={t("dashboard.manageText")} icon={Clapperboard} />
        <ActionCard
          to="/app/credits"
          title={t("dashboard.creditsTitle")}
          text={d && !d.credits_enforced ? t("dashboard.creditsFree") : `${(d?.credits ?? 0).toLocaleString()} ${t("common.credits")}`}
          icon={Coins}
        />
      </div>

      {!d ? (
        <div className="grid gap-4 md:grid-cols-4">
          {Array.from({ length: 4 }, (_, i) => (
            <Skeleton key={i} className="h-28 rounded-2xl bg-white/5" />
          ))}
        </div>
      ) : (
        <>
          <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
            <Stat label={t("dashboard.totalVideos")} value={d.totals.videos} icon={Clapperboard} />
            <Stat label={t("dashboard.completed")} value={d.by_status.completed} icon={Sparkles} />
            <Stat label={t("dashboard.totalProjects")} value={d.totals.projects} icon={FolderKanban} />
            <Stat label={t("dashboard.creditsSpent")} value={d.totals.credits_spent} icon={Coins} />
          </div>

          <div className="grid gap-4 lg:grid-cols-3">
            <GlassCard className="p-5 lg:col-span-2">
              <h2 className="text-base font-semibold">{t("dashboard.activity")}</h2>
              {d.daily.length === 0 ? (
                <p className="py-16 text-center text-sm text-muted-foreground">{t("dashboard.noData")}</p>
              ) : (
                <>
                  <div className="mt-4 h-64" aria-hidden>
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={d.daily} margin={{ left: -20, right: 8, top: 8 }}>
                        <defs>
                          {[
                            ["c", CREATED],
                            ["f", COMPLETED],
                          ].map(([id, color]) => (
                            <linearGradient key={id} id={`g-${id}`} x1="0" y1="0" x2="0" y2="1">
                              <stop offset="0%" stopColor={color} stopOpacity={0.35} />
                              <stop offset="100%" stopColor={color} stopOpacity={0} />
                            </linearGradient>
                          ))}
                        </defs>
                        <CartesianGrid vertical={false} stroke="rgba(255,255,255,0.06)" />
                        <XAxis dataKey="date" tickFormatter={fmtDay} tick={{ fill: "#A1A1AA", fontSize: 12 }} axisLine={false} tickLine={false} minTickGap={24} />
                        <YAxis allowDecimals={false} tick={{ fill: "#A1A1AA", fontSize: 12 }} axisLine={false} tickLine={false} />
                        <Tooltip
                          cursor={{ stroke: "rgba(255,255,255,0.25)", strokeWidth: 1 }}
                          labelFormatter={(v) => fmtDay(String(v))}
                          contentStyle={{ background: "rgba(24,24,27,0.92)", border: "1px solid rgba(255,255,255,0.12)", borderRadius: 12, backdropFilter: "blur(12px)" }}
                          labelStyle={{ color: "#fff" }}
                          itemStyle={{ color: "#D4D4D8" }}
                        />
                        <Legend iconType="circle" wrapperStyle={{ fontSize: 12, color: "#D4D4D8" }} />
                        <Area type="monotone" dataKey="created" name={t("dashboard.created")} stroke={CREATED} strokeWidth={2} fill="url(#g-c)" activeDot={{ r: 5, strokeWidth: 2, stroke: "#18181B" }} />
                        <Area type="monotone" dataKey="completed" name={t("dashboard.finished")} stroke={COMPLETED} strokeWidth={2} fill="url(#g-f)" activeDot={{ r: 5, strokeWidth: 2, stroke: "#18181B" }} />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                  <table className="sr-only">
                    <caption>{t("dashboard.activity")}</caption>
                    <thead>
                      <tr>
                        <th scope="col">Data</th>
                        <th scope="col">{t("dashboard.created")}</th>
                        <th scope="col">{t("dashboard.finished")}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {d.daily.map((r) => (
                        <tr key={r.date}>
                          <td>{fmtDay(r.date)}</td>
                          <td>{r.created}</td>
                          <td>{r.completed}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </>
              )}
            </GlassCard>

            <GlassCard className="p-5">
              <h2 className="text-base font-semibold">{t("dashboard.byStatus")}</h2>
              <ul className="mt-4 flex flex-col gap-3">
                {STATUSES.map((s, i) => (
                  <li key={s} className="flex items-center gap-3">
                    <StatusBadge status={s} className="w-44 shrink-0" />
                    <div className="h-2 flex-1 overflow-hidden rounded-full bg-white/5">
                      <motion.div
                        className="h-full rounded-full bg-brand"
                        initial={{ width: 0 }}
                        animate={{ width: `${(d.by_status[s] / maxStatus) * 100}%` }}
                        transition={{ delay: 0.1 + i * 0.05, duration: 0.8, ease: [0.22, 1, 0.36, 1] }}
                      />
                    </div>
                    <span className="w-6 text-right text-sm tabular">{d.by_status[s]}</span>
                  </li>
                ))}
              </ul>
              <h2 className="mt-8 text-base font-semibold">{t("dashboard.byProject")}</h2>
              <ul className="mt-4 flex flex-col gap-3">
                {d.by_project.map((p, i) => (
                  <li key={p.project}>
                    <div className="flex justify-between text-sm">
                      <span className="truncate">{p.project}</span>
                      <span className="tabular text-muted-foreground">{p.videos}</span>
                    </div>
                    <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-white/5">
                      <motion.div
                        className="h-full rounded-full bg-gradient-to-r from-brand to-brand-accent"
                        initial={{ width: 0 }}
                        animate={{ width: `${(p.videos / maxProject) * 100}%` }}
                        transition={{ delay: 0.2 + i * 0.05, duration: 0.8, ease: [0.22, 1, 0.36, 1] }}
                      />
                    </div>
                  </li>
                ))}
              </ul>
            </GlassCard>
          </div>
        </>
      )}
    </div>
  );
}
