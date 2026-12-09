import { FolderKanban, MoreHorizontal, Pencil, Plus, Trash2 } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { toast } from "sonner";
import { GlassCard } from "@/components/GlassCard";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError, type Project } from "@/lib/api";
import { useProjectMutations, useProjects } from "@/lib/queries";

type Mode = { kind: "create" } | { kind: "rename"; project: Project } | { kind: "delete"; project: Project } | null;

export default function Projects() {
  const { t, i18n } = useTranslation();
  const projects = useProjects();
  const m = useProjectMutations();
  const [mode, setMode] = useState<Mode>(null);
  const [name, setName] = useState("");
  const onError = (e: unknown) => toast.error(e instanceof ApiError ? e.message : t("common.errorTitle"));
  const close = () => setMode(null);
  const open = (next: Mode) => {
    setName(next && next.kind === "rename" ? next.project.name : "");
    setMode(next);
  };

  function save(e: FormEvent) {
    e.preventDefault();
    if (!name.trim() || !mode) return;
    if (mode.kind === "create") m.create.mutate(name.trim(), { onSuccess: close, onError });
    if (mode.kind === "rename") m.rename.mutate({ id: mode.project.id, name: name.trim() }, { onSuccess: close, onError });
  }

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold sm:text-4xl">{t("projects.title")}</h1>
          <p className="mt-1 text-muted-foreground">{t("projects.subtitle")}</p>
        </div>
        <Button onClick={() => open({ kind: "create" })}>
          <Plus className="size-4" /> {t("projects.new")}
        </Button>
      </div>

      {projects.isPending ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 3 }, (_, i) => (
            <Skeleton key={i} className="h-36 rounded-2xl bg-white/5" />
          ))}
        </div>
      ) : projects.data?.length ? (
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <AnimatePresence initial={false}>
            {projects.data.map((p, i) => (
              <motion.li key={p.id} layout initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0, transition: { delay: i * 0.04 } }} exit={{ opacity: 0, scale: 0.95 }}>
                <GlassCard tilt className="h-full p-5">
                  <div className="flex items-start justify-between">
                    <span className="grid size-11 place-items-center rounded-xl bg-brand/15 text-brand-accent">
                      <FolderKanban className="size-5" aria-hidden />
                    </span>
                    <DropdownMenu>
                      <DropdownMenuTrigger asChild>
                        <Button variant="ghost" size="icon" aria-label={`${t("common.rename")} / ${t("common.delete")}`}>
                          <MoreHorizontal className="size-4" />
                        </Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end" className="glass-strong">
                        <DropdownMenuItem onSelect={() => open({ kind: "rename", project: p })}>
                          <Pencil className="size-4" /> {t("common.rename")}
                        </DropdownMenuItem>
                        <DropdownMenuItem className="text-destructive focus:text-destructive" onSelect={() => open({ kind: "delete", project: p })}>
                          <Trash2 className="size-4" /> {t("common.delete")}
                        </DropdownMenuItem>
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </div>
                  <Link to={`/app/videos?project=${p.id}`} className="mt-5 block hover:underline">
                    <h2 className="truncate text-lg font-semibold">{p.name}</h2>
                  </Link>
                  <p className="mt-1 text-sm text-muted-foreground">
                    {t("projects.videos", { count: p.video_count })} · {new Date(p.updated_at).toLocaleDateString(i18n.language)}
                  </p>
                </GlassCard>
              </motion.li>
            ))}
          </AnimatePresence>
        </ul>
      ) : (
        <GlassCard className="flex flex-col items-center gap-4 py-16 text-center">
          <FolderKanban className="size-10 text-muted-foreground" aria-hidden />
          <p className="text-muted-foreground">{t("projects.empty")}</p>
          <Button onClick={() => open({ kind: "create" })}>{t("projects.new")}</Button>
        </GlassCard>
      )}

      <Dialog open={mode?.kind === "create" || mode?.kind === "rename"} onOpenChange={(o) => !o && close()}>
        <DialogContent className="glass-strong">
          <form onSubmit={save} className="flex flex-col gap-4">
            <DialogHeader>
              <DialogTitle>{mode?.kind === "rename" ? t("common.rename") : t("projects.new")}</DialogTitle>
            </DialogHeader>
            <div className="flex flex-col gap-2">
              <Label htmlFor="project-name">{t("projects.name")}</Label>
              <Input id="project-name" autoFocus maxLength={120} placeholder={t("projects.namePlaceholder")} value={name} onChange={(e) => setName(e.target.value)} />
            </div>
            <DialogFooter>
              <Button type="button" variant="ghost" onClick={close}>
                {t("common.cancel")}
              </Button>
              <Button type="submit" disabled={!name.trim() || m.create.isPending || m.rename.isPending}>
                {t("common.save")}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      <Dialog open={mode?.kind === "delete"} onOpenChange={(o) => !o && close()}>
        <DialogContent className="glass-strong">
          <DialogHeader>
            <DialogTitle>
              {t("common.delete")} “{mode?.kind === "delete" ? mode.project.name : ""}”
            </DialogTitle>
            <DialogDescription>{t("common.confirmDelete")}</DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="ghost" onClick={close}>
              {t("common.cancel")}
            </Button>
            <Button variant="destructive" disabled={m.remove.isPending} onClick={() => mode?.kind === "delete" && m.remove.mutate(mode.project.id, { onSuccess: close, onError })}>
              {t("common.delete")}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
