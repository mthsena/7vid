import { Check } from "lucide-react";
import { motion } from "motion/react";
import { useTranslation } from "react-i18next";
import type { Preset } from "@/lib/api";
import { cn } from "@/lib/utils";

const SIZE: Record<string, string> = { small: "text-[10px]", medium: "text-xs", large: "text-sm", xlarge: "text-base" };
const POS: Record<string, string> = {
  top: "items-start justify-center pt-3",
  top_left: "items-start justify-start p-3",
  top_right: "items-start justify-end p-3",
  center: "items-center justify-center",
  bottom: "items-end justify-center pb-3",
  bottom_left: "items-end justify-start p-3",
  bottom_right: "items-end justify-end p-3",
};

/** Amostra do modelo: frase de exemplo com a aparência do estilo (cores, caixa, contorno, posição), sem gerar nada. */
function Sample({ style, kind }: { style: Record<string, unknown>; kind: "subtitles" | "thumbnail" }) {
  const s = style as Record<string, string | boolean | number | undefined>;
  const accent = typeof s.accent === "string" && s.accent !== "auto" ? s.accent : "#FDE047";
  const words = kind === "thumbnail" ? ["O", "SEGREDO", "DO", "CAFÉ"] : ["o", "café", "perfeito", "começa", "aqui"];
  const shown = Number(s.max_words) > 0 ? words.slice(0, Number(s.max_words)) : words;
  const key = kind === "thumbnail" ? 1 : Math.min(1, shown.length - 1);
  const boxed = s.highlight_style === "box";
  return (
    <div className={cn("flex h-full w-full", POS[String(s.position ?? "bottom")] ?? POS.bottom)}>
      <span
        className={cn(
          "max-w-[90%] text-center leading-tight",
          SIZE[String(s.size ?? "medium")],
          (s.bold || kind === "thumbnail") && "font-extrabold",
          s.uppercase && "uppercase",
          s.box && "rounded bg-black/70 px-1.5 py-0.5",
        )}
        style={{
          color: String(s.primary ?? "#FFFFFF"),
          fontFamily: `"${String(s.font ?? "Inter")}", Inter, sans-serif`,
          textShadow: s.outline !== false ? "0 0 2px #000, 0 0 2px #000, 0 2px 4px rgba(0,0,0,.6)" : undefined,
        }}
      >
        {shown.map((w, i) => (
          <span key={i}>
            <span
              className={cn(i === key && boxed && "rounded px-1")}
              style={i === key ? (boxed ? { background: accent } : { color: accent }) : undefined}
            >
              {w}
            </span>{" "}
          </span>
        ))}
      </span>
    </div>
  );
}

/** Galeria dos 6 modelos de legenda ou capa do motor (engine/configs/presets.json). */
export function PresetGallery({
  kind,
  presets,
  value,
  onChange,
  disabled,
}: {
  kind: "subtitles" | "thumbnail";
  presets: Record<string, Preset>;
  value: string | null;
  onChange: (v: string) => void;
  disabled?: boolean;
}) {
  const { t } = useTranslation();
  return (
    <div role="radiogroup" className={cn("grid grid-cols-2 gap-3 sm:grid-cols-3", disabled && "pointer-events-none opacity-40")}>
      {Object.entries(presets).map(([id, p]) => {
        const active = value === id;
        return (
          <motion.button
            key={id}
            type="button"
            role="radio"
            aria-checked={active}
            whileHover={{ y: -3 }}
            whileTap={{ scale: 0.97 }}
            onClick={() => onChange(id)}
            className={cn(
              "group relative overflow-hidden rounded-xl border text-left transition-colors focus-visible:outline-2 focus-visible:outline-ring",
              active ? "border-brand bg-brand/10" : "border-white/10 bg-white/[0.03] hover:border-white/25",
            )}
          >
            <div className="relative aspect-video overflow-hidden bg-[radial-gradient(circle_at_30%_20%,#7c3aed55,transparent_60%),linear-gradient(135deg,#3f3f46,#18181b)]">
              <div aria-hidden className="absolute inset-0 bg-[linear-gradient(transparent_60%,rgba(0,0,0,0.45))]" />
              <div className="absolute inset-0">
                <Sample style={p.style} kind={kind} />
              </div>
            </div>
            <div className="p-2.5">
              <p className="text-sm font-medium">{t(`presets.${kind}.${id}.label`, { defaultValue: p.label })}</p>
              <p className="line-clamp-2 text-xs text-muted-foreground">{t(`presets.${kind}.${id}.description`, { defaultValue: p.description })}</p>
            </div>
            {active && (
              <motion.span
                layoutId={`preset-${kind}`}
                className="absolute right-2 top-2 grid size-6 place-items-center rounded-full bg-brand text-white"
              >
                <Check className="size-3.5" />
              </motion.span>
            )}
          </motion.button>
        );
      })}
    </div>
  );
}
