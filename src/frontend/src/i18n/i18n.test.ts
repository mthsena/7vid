import presets from "../../../../engine/configs/presets.json";
import brief from "../../../../engine/configs/brief.json";
import enUS from "./en-US";
import esES from "./es-ES";
import ptBR from "./pt-BR";

/** Caminhos de todas as folhas (listas contam como folha com o tamanho). */
function paths(o: unknown, prefix = ""): string[] {
  if (Array.isArray(o)) return [`${prefix}[${o.length}]`, ...o.flatMap((x, i) => paths(x, `${prefix}[${i}]`))];
  if (o && typeof o === "object") return Object.entries(o).flatMap(([k, v]) => paths(v, prefix ? `${prefix}.${k}` : k));
  return [prefix];
}

describe("traduções", () => {
  it.each([
    ["en-US", enUS],
    ["es-ES", esES],
  ])("%s tem as mesmas chaves do pt-BR", (_, other) => {
    expect(paths(other).sort()).toEqual(paths(ptBR).sort());
  });

  it("cobre todos os modelos de legenda e capa do motor", () => {
    for (const kind of ["subtitles", "thumbnail"] as const)
      expect(Object.keys(ptBR.presets[kind]).sort()).toEqual(Object.keys(presets[kind]).sort());
  });

  it("cobre todas as opções do briefing exibidas", () => {
    const p = brief.properties as Record<string, { enum?: string[] }>;
    for (const k of ["resolution", "visual_style", "visual_mode"] as const)
      expect(Object.keys(ptBR.options[k]).sort()).toEqual([...(p[k].enum ?? [])].sort());
    expect(Object.keys(ptBR.options.source).sort()).toEqual([...(p.music_source.enum ?? [])].sort());
  });
});
