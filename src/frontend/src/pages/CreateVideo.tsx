import { Captions, Clapperboard, FileText, Image, Loader2, Mic, Music, Package, Palette, Plus, Sparkles } from "lucide-react";
import { motion } from "motion/react";
import { useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router";
import { toast } from "sonner";
import { GlassCard } from "@/components/GlassCard";
import { PresetGallery } from "@/components/PresetGallery";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { Textarea } from "@/components/ui/textarea";
import { ApiError, type Brief, type JsonSchema } from "@/lib/api";
import { useCatalog, useProjectMutations, useProjects, useVideoMutations } from "@/lib/queries";
import { cn } from "@/lib/utils";

/** Opções de um campo do schema do motor (enum direto ou $ref para common.json). */
function enumOf(field: JsonSchema | undefined, common: Record<string, JsonSchema>): string[] {
  if (!field) return [];
  if (field.enum) return field.enum.map(String);
  const ref = field.$ref?.split("/").pop();
  return (ref && common[ref]?.enum?.map(String)) || [];
}

function Section({ icon: Icon, title, children, delay = 0 }: { icon: typeof Sparkles; title: string; children: ReactNode; delay?: number }) {
  return (
    <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay, duration: 0.4, ease: [0.22, 1, 0.36, 1] }}>
      <GlassCard className="p-6">
        <h2 className="mb-5 flex items-center gap-2 text-lg font-semibold">
          <span className="grid size-8 place-items-center rounded-lg bg-brand/15 text-brand-accent">
            <Icon className="size-4" aria-hidden />
          </span>
          {title}
        </h2>
        <div className="flex flex-col gap-5">{children}</div>
      </GlassCard>
    </motion.div>
  );
}

/** Seleção em pílulas para poucas opções; o valor padrão do schema aparece marcado. */
function Pills({ label, options, value, onChange, labelOf, def }: { label: string; options: string[]; value: string; onChange: (v: string) => void; labelOf: (o: string) => string; def?: unknown }) {
  const { t } = useTranslation();
  return (
    <fieldset>
      <legend className="mb-2 text-sm font-medium">{label}</legend>
      <div className="flex flex-wrap gap-2">
        {options.map((o) => (
          <button
            key={o}
            type="button"
            aria-pressed={value === o}
            onClick={() => onChange(o)}
            className={cn(
              "relative h-10 rounded-full border px-4 text-sm transition-colors focus-visible:outline-2 focus-visible:outline-ring",
              value === o ? "border-brand bg-brand/20 text-foreground" : "border-white/10 bg-white/[0.03] text-muted-foreground hover:text-foreground",
            )}
          >
            {labelOf(o)}
            {o === def && <span className="ml-1.5 text-[10px] uppercase tracking-wider text-muted-foreground">{t("common.default")}</span>}
          </button>
        ))}
      </div>
    </fieldset>
  );
}

function Toggle({ id, label, checked, onChange, disabled }: { id: string; label: string; checked: boolean; onChange: (v: boolean) => void; disabled?: boolean }) {
  return (
    <div className="flex min-h-11 items-center justify-between gap-4">
      <Label htmlFor={id} className={cn("text-sm", disabled && "opacity-50")}>
        {label}
      </Label>
      <Switch id={id} checked={checked} onCheckedChange={onChange} disabled={disabled} />
    </div>
  );
}

function Field({ id, label, hint, optional, children }: { id: string; label: string; hint?: string; optional?: boolean; children: ReactNode }) {
  const { t } = useTranslation();
  return (
    <div className="flex flex-col gap-2">
      <Label htmlFor={id}>
        {label}
        {optional && <span className="text-xs font-normal text-muted-foreground">({t("common.optional")})</span>}
      </Label>
      {children}
      {hint && <p className="text-xs text-muted-foreground">{hint}</p>}
    </div>
  );
}

export default function CreateVideo() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const catalog = useCatalog();
  const projects = useProjects();
  const projectMut = useProjectMutations();
  const videoMut = useVideoMutations();

  const props = catalog.data?.brief.properties ?? {};
  const common = catalog.data?.common.$defs ?? {};
  const fmt = props.formats?.properties ?? {};
  const d = (k: string) => String(props[k]?.default ?? "");

  const [projectId, setProjectId] = useState("");
  const [newProject, setNewProject] = useState("");
  const [title, setTitle] = useState("");
  const [f, setF] = useState<Record<string, string>>({});
  const [narration, setNarration] = useState("");
  const [speech, setSpeech] = useState(true);
  const [subs, setSubs] = useState({ enabled: true, burn_in: true, file: true, preset: "classic" as string | null });
  const [thumb, setThumb] = useState({ on: false, preset: "bold" as string | null, text: "" });
  const [kit, setKit] = useState(true);

  // Sem escolha explícita, usa o projeto mais recente.
  const selectedProject = projectId || projects.data?.[0]?.id || "";

  const val = (k: string) => f[k] ?? d(k);
  const set = (k: string) => (v: string) => setF((s) => ({ ...s, [k]: v }));
  const fmtVal = (k: string) => f[`formats.${k}`] ?? String(fmt[k]?.default ?? "");
  const noDestination = subs.enabled && !subs.burn_in && !subs.file;

  /** Só envia o que o cliente escolheu; o servidor aplica modelos e padrões do schema e valida. */
  function brief(): Brief {
    const b: Brief = { theme: f.theme?.trim() ?? "", audience: f.audience?.trim() ?? "", purpose: f.purpose?.trim() ?? "" };
    for (const k of ["language", "aspect_ratio", "resolution", "visual_style", "visual_mode", "music_source", "sfx_source"]) if (f[k]) b[k] = f[k];
    if (f.duration_seconds) b.duration_seconds = Number(f.duration_seconds);
    if (!speech) b.voices = [];
    else if (narration.trim()) b.narration_text = narration.trim();
    b.subtitles = subs.enabled ? { enabled: true, burn_in: subs.burn_in, file: subs.file, ...(subs.preset ? { preset: subs.preset } : {}) } : { enabled: false };
    const formats = Object.fromEntries(["video", "thumbnail", "subtitle"].filter((k) => f[`formats.${k}`]).map((k) => [k, f[`formats.${k}`]]));
    if (Object.keys(formats).length) b.formats = formats;
    b.thumbnail = thumb.on;
    if (thumb.on) {
      if (thumb.preset) b.thumbnail_style = { preset: thumb.preset };
      if (thumb.text.trim()) b.thumbnail_text = thumb.text.trim();
    }
    b.publishing_kit = kit;
    return b;
  }

  async function submit(generate: boolean) {
    const b = brief();
    if (!b.theme || !b.audience || !b.purpose) return toast.error(t("create.required"));
    if (noDestination) return toast.error(t("create.needDestination"));
    try {
      let pid = selectedProject;
      if (newProject.trim()) pid = (await projectMut.create.mutateAsync(newProject.trim())).id;
      if (!pid) return toast.error(t("create.chooseProject"));
      const v = await videoMut.create.mutateAsync({ project_id: pid, title: title.trim() || undefined, brief: b });
      if (generate) await videoMut.generate.mutateAsync(v.id);
      toast.success(t(generate ? "create.created" : "create.saved"));
      navigate(`/app/videos/${v.id}`);
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : t("common.errorTitle"));
    }
  }

  const busy = projectMut.create.isPending || videoMut.create.isPending || videoMut.generate.isPending;
  const opt = (group: string) => (o: string) => t(`options.${group}.${o}`, { defaultValue: o });

  if (catalog.isPending)
    return (
      <div className="grid place-items-center py-24 text-muted-foreground">
        <Loader2 className="size-6 animate-spin" aria-label={t("common.loading")} />
      </div>
    );

  return (
    <form
      className="mx-auto flex max-w-3xl flex-col gap-6"
      onSubmit={(e) => {
        e.preventDefault();
        void submit(true);
      }}
    >
      <div>
        <h1 className="text-3xl font-bold sm:text-4xl">{t("create.title")}</h1>
        <p className="mt-1 text-muted-foreground">{t("create.subtitle")}</p>
      </div>

      <Section icon={Sparkles} title={t("create.sections.essentials")}>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field id="project" label={t("create.project")}>
            {projects.data?.length && !newProject ? (
              <div className="flex gap-2">
                <Select value={selectedProject} onValueChange={setProjectId}>
                  <SelectTrigger id="project" className="flex-1">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {projects.data.map((p) => (
                      <SelectItem key={p.id} value={p.id}>
                        {p.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <Button type="button" variant="outline" size="icon" onClick={() => setNewProject(" ")} aria-label={t("create.newProject")}>
                  <Plus className="size-4" />
                </Button>
              </div>
            ) : (
              <Input id="project" placeholder={t("projects.namePlaceholder")} value={newProject.trimStart()} onChange={(e) => setNewProject(e.target.value)} />
            )}
          </Field>
          <Field id="title" label={t("create.videoTitle")} optional>
            <Input id="title" value={title} onChange={(e) => setTitle(e.target.value)} />
          </Field>
        </div>
        {(["theme", "audience", "purpose"] as const).map((k) => (
          <Field key={k} id={k} label={t(`create.${k}`)}>
            <Input id={k} required placeholder={t(`create.${k}Placeholder`)} value={f[k] ?? ""} onChange={(e) => set(k)(e.target.value)} />
          </Field>
        ))}
      </Section>

      <Section icon={Clapperboard} title={t("create.sections.format")} delay={0.05}>
        <Pills label={t("create.aspect_ratio")} options={enumOf(props.aspect_ratio, common)} value={val("aspect_ratio")} onChange={set("aspect_ratio")} labelOf={opt("aspect_ratio")} def={props.aspect_ratio?.default} />
        <Pills label={t("create.resolution")} options={enumOf(props.resolution, common)} value={val("resolution")} onChange={set("resolution")} labelOf={opt("resolution")} def={props.resolution?.default} />
        <Pills label={t("create.language")} options={enumOf(props.language, common)} value={val("language")} onChange={set("language")} labelOf={opt("language")} def={props.language?.default} />
        <Field id="duration" label={t("create.duration")} hint={t("create.durationHint")} optional>
          <Input id="duration" type="number" min={1} inputMode="numeric" className="max-w-40" value={f.duration_seconds ?? ""} onChange={(e) => set("duration_seconds")(e.target.value)} />
        </Field>
      </Section>

      <Section icon={Palette} title={t("create.sections.style")} delay={0.1}>
        <Pills label={t("create.visual_style")} options={enumOf(props.visual_style, common)} value={val("visual_style")} onChange={set("visual_style")} labelOf={opt("visual_style")} def={props.visual_style?.default} />
        <Pills label={t("create.visual_mode")} options={enumOf(props.visual_mode, common)} value={val("visual_mode")} onChange={set("visual_mode")} labelOf={opt("visual_mode")} def={props.visual_mode?.default} />
      </Section>

      <Section icon={Mic} title={t("create.sections.narration")} delay={0.15}>
        <Toggle id="no-speech" label={t("create.noNarration")} checked={!speech} onChange={(v) => setSpeech(!v)} />
        <Field id="narration" label={t("create.narrationText")} hint={t("create.narrationHint")} optional>
          <Textarea id="narration" rows={5} disabled={!speech} placeholder={t("create.narrationPlaceholder")} value={narration} onChange={(e) => setNarration(e.target.value)} />
        </Field>
        {speech && <p className="text-xs text-muted-foreground">{t("create.voiceAuto")}</p>}
      </Section>

      <Section icon={Captions} title={t("create.sections.subtitles")} delay={0.2}>
        <Toggle id="subs" label={t("create.subtitlesOn")} checked={subs.enabled} onChange={(v) => setSubs((s) => ({ ...s, enabled: v }))} disabled={!speech} />
        {subs.enabled && speech && (
          <>
            <div className="grid gap-2 sm:grid-cols-2">
              <Toggle id="burn" label={t("create.burnIn")} checked={subs.burn_in} onChange={(v) => setSubs((s) => ({ ...s, burn_in: v }))} />
              <Toggle id="file" label={t("create.file")} checked={subs.file} onChange={(v) => setSubs((s) => ({ ...s, file: v }))} />
            </div>
            {noDestination && (
              <p role="alert" className="text-sm text-warning">
                {t("create.needDestination")}
              </p>
            )}
            {subs.file && (
              <Pills label={t("create.subtitleFormat")} options={enumOf(fmt.subtitle, common)} value={fmtVal("subtitle")} onChange={set("formats.subtitle")} labelOf={(o) => o.toUpperCase()} def={fmt.subtitle?.default} />
            )}
            {subs.burn_in && (
              <div>
                <p className="mb-3 text-sm font-medium">{t("create.subtitleModel")}</p>
                <PresetGallery kind="subtitles" presets={catalog.data?.presets.subtitles ?? {}} value={subs.preset} onChange={(p) => setSubs((s) => ({ ...s, preset: p }))} />
              </div>
            )}
          </>
        )}
      </Section>

      <Section icon={Image} title={t("create.sections.thumbnail")} delay={0.25}>
        <Toggle id="thumb" label={t("create.thumbnailOn")} checked={thumb.on} onChange={(v) => setThumb((s) => ({ ...s, on: v }))} />
        {thumb.on && (
          <>
            <PresetGallery kind="thumbnail" presets={catalog.data?.presets.thumbnail ?? {}} value={thumb.preset} onChange={(p) => setThumb((s) => ({ ...s, preset: p }))} />
            <Field id="thumb-text" label={t("create.thumbnailText")} hint={t("create.thumbnailTextHint")} optional>
              <Input id="thumb-text" value={thumb.text} onChange={(e) => setThumb((s) => ({ ...s, text: e.target.value }))} />
            </Field>
            <Pills label={t("create.thumbFormat")} options={enumOf(fmt.thumbnail, common)} value={fmtVal("thumbnail")} onChange={set("formats.thumbnail")} labelOf={(o) => o.toUpperCase()} def={fmt.thumbnail?.default} />
          </>
        )}
      </Section>

      <Section icon={Music} title={t("create.sections.sound")} delay={0.3}>
        <Pills label={t("create.music_source")} options={enumOf(props.music_source, common)} value={val("music_source")} onChange={set("music_source")} labelOf={opt("source")} def={props.music_source?.default} />
        <Pills label={t("create.sfx_source")} options={enumOf(props.sfx_source, common)} value={val("sfx_source")} onChange={set("sfx_source")} labelOf={opt("source")} def={props.sfx_source?.default} />
      </Section>

      <Section icon={Package} title={t("create.sections.delivery")} delay={0.35}>
        <Pills label={t("create.videoFormat")} options={enumOf(fmt.video, common)} value={fmtVal("video")} onChange={set("formats.video")} labelOf={(o) => o.toUpperCase()} def={fmt.video?.default} />
        <Toggle id="kit" label={t("create.publishingKit")} checked={kit} onChange={setKit} />
      </Section>

      <div className="glass-strong sticky bottom-4 z-20 flex flex-col-reverse gap-3 rounded-2xl p-3 sm:flex-row sm:justify-end">
        <Button type="button" variant="ghost" disabled={busy} onClick={() => void submit(false)}>
          <FileText className="size-4" /> {t("create.saveDraft")}
        </Button>
        <Button type="submit" size="lg" disabled={busy || noDestination} className="shimmer">
          {busy ? <Loader2 className="size-4 animate-spin" /> : <Sparkles className="size-4" />} {t("create.submit")}
        </Button>
      </div>
    </form>
  );
}
