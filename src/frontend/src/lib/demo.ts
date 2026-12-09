/**
 * Modo demonstração: responde como o 7Vid Server, em memória, para navegar por todas as telas sem servidor nem login.
 * Usa o schema e os modelos reais do motor (engine/configs). A produção é simulada: as etapas avançam sozinhas e param
 * nos gates de aprovação, como no servidor. Ligado por VITE_DEMO=true ou pelo botão da tela de login em desenvolvimento.
 */
import brief from "../../../../engine/configs/brief.json";
import common from "../../../../engine/configs/common.json";
import presets from "../../../../engine/configs/presets.json";
import { ApiError, type Brief, type Me, type Notification, type Project, type Step, type Video } from "./api";

import { leaveDemo } from "./demo-mode";

const STEPS: Omit<Step, "status" | "cost_credits">[] = [
  { name: "strategy", paid: false, gate: null },
  { name: "script", paid: false, gate: null },
  { name: "estimate", paid: false, gate: "script" },
  { name: "voice", paid: true, gate: null },
  { name: "images", paid: true, gate: null },
  { name: "storyboard", paid: false, gate: "storyboard" },
  { name: "animation", paid: true, gate: null },
  { name: "thumbnail", paid: true, gate: null },
  { name: "audio", paid: true, gate: null },
  { name: "captions", paid: false, gate: null },
  { name: "render", paid: false, gate: null },
  { name: "quality", paid: false, gate: null },
  { name: "delivery", paid: false, gate: null },
];

type DemoVideo = Video & { done: number; approved: string[] };
const iso = (daysAgo: number) => new Date(Date.now() - daysAgo * 86_400_000).toISOString();
const uid = () => crypto.randomUUID();
const B = (theme: string, extra: Record<string, unknown> = {}): Brief => ({
  theme,
  audience: "Iniciantes",
  purpose: "Reels",
  ...extra,
});

const state = {
  signedIn: true,
  me: {
    user: { id: "demo", email: "demo@7vid.ai", name: "Demo", avatar_url: null, locale: "pt-BR" },
    credits: 0,
    credits_enforced: false,
  } as Me,
  projects: [] as Project[],
  videos: [] as DemoVideo[],
  notifications: [] as Notification[],
};

function seed() {
  const p1 = { id: uid(), name: "Canal de café", created_at: iso(20), updated_at: iso(1), video_count: 0 };
  const p2 = { id: uid(), name: "Anúncios da loja", created_at: iso(12), updated_at: iso(3), video_count: 0 };
  state.projects = [p1, p2];
  const make = (p: Project, title: string, status: Video["status"], done: number, daysAgo: number, extra = {}) => {
    const v: DemoVideo = {
      id: uid(),
      project_id: p.id,
      title,
      status,
      brief: B(title, extra),
      pending_approval: null,
      estimate_credits: done >= 3 ? 1840 : null,
      estimate_is_approximate: true,
      spent_credits: 0,
      current_step: null,
      error_code: null,
      outputs: {},
      created_at: iso(daysAgo),
      updated_at: iso(daysAgo),
      completed_at: null,
      done,
      approved: [],
    };
    sync(v);
    return v;
  };
  const completed = make(p1, "Como escolher um café especial", "completed", 13, 9, { aspect_ratio: "9:16" });
  completed.approved = ["script", "storyboard"];
  completed.outputs = { video: "#", thumbnail: "#", subtitles: "#", publishing: "#" };
  completed.completed_at = iso(9);
  const failed = make(p1, "5 erros ao moer café", "failed", 6, 4, { subtitles: { preset: "karaoke" } });
  failed.approved = ["script", "storyboard"];
  failed.error_code = "provider_timeout";
  const waiting = make(p2, "Promoção de inverno", "awaiting_approval", 3, 2, { aspect_ratio: "1:1", thumbnail: true });
  waiting.pending_approval = "script";
  const running = make(p2, "Lançamento da nova linha", "processing", 4, 1, { thumbnail: true });
  running.approved = ["script"];
  const draft = make(p1, "Origem do café arábica", "draft", 0, 0);
  state.videos = [draft, running, waiting, failed, completed].map(sync);
  for (const d of [3, 5, 6, 7, 11, 14, 16, 18, 22, 25]) {
    const extra = make(d % 2 ? p1 : p2, `Vídeo de exemplo ${d}`, "completed", 13, d);
    extra.completed_at = iso(d);
    state.videos.push(sync(extra));
  }
  state.notifications = [
    { id: uid(), kind: "approval_needed", video_id: waiting.id, payload: { stage: "script" }, created_at: iso(2), read_at: null },
    { id: uid(), kind: "video_completed", video_id: completed.id, payload: { title: completed.title }, created_at: iso(9), read_at: null },
  ];
  if (running.status === "processing") tick(running);
}

/** Recalcula créditos e etapa atual a partir de quantas etapas foram concluídas. */
function sync(v: DemoVideo): DemoVideo {
  v.spent_credits = STEPS.slice(0, v.done).filter((s) => s.paid).length * 230;
  v.current_step = v.status === "completed" || v.status === "draft" ? null : (STEPS[Math.min(v.done, 12)].name ?? null);
  return v;
}

function steps(v: DemoVideo): Step[] {
  return STEPS.map((s, i) => ({
    ...s,
    status: i < v.done ? "done" : i === v.done && v.status === "processing" ? "running" : i === v.done && v.status === "failed" ? "failed" : "pending",
    cost_credits: i < v.done && s.paid ? 230 : 0,
  }));
}

/** Avança uma etapa a cada 1,6 s até o fim ou o próximo gate não aprovado, como o worker real. */
function tick(v: DemoVideo) {
  setTimeout(() => {
    if (v.status !== "processing") return;
    v.done += 1;
    const step = STEPS[v.done - 1];
    if (step.name === "estimate") v.estimate_credits = 1840;
    if (step.gate && !v.approved.includes(step.gate)) {
      v.status = "awaiting_approval";
      v.pending_approval = step.gate;
      notify("approval_needed", v, { stage: step.gate });
    } else if (v.done >= STEPS.length) {
      v.status = "completed";
      v.completed_at = new Date().toISOString();
      v.outputs = { video: "#", thumbnail: "#", subtitles: "#", publishing: "#" };
      notify("video_completed", v, { title: v.title });
    } else tick(v);
    v.updated_at = new Date().toISOString();
    sync(v);
  }, 1600);
}

function notify(kind: Notification["kind"], v: DemoVideo, payload: Record<string, unknown>) {
  state.notifications.unshift({ id: uid(), kind, video_id: v.id, payload, created_at: new Date().toISOString(), read_at: null });
}

function start(v: DemoVideo) {
  v.status = "processing";
  v.error_code = null;
  sync(v);
  tick(v);
}

const out = (v: DemoVideo): Video => {
  const { done: _d, approved: _a, ...rest } = v;
  return rest;
};
const detail = (v: DemoVideo) => ({ ...out(v), effective_brief: v.brief, steps: steps(v) });
const find = (id: string) => {
  const v = state.videos.find((x) => x.id === id);
  if (!v) throw new ApiError(404, "not_found", "Não encontrado.");
  return v;
};

export async function demoApi<T>(path: string, method: string, body: unknown): Promise<T> {
  if (!state.projects.length) seed();
  await new Promise((r) => setTimeout(r, 220)); // latência de rede, para ver os estados de carregamento
  const [route, query] = path.split("?");
  const params = new URLSearchParams(query);
  const parts = route.split("/").filter(Boolean);
  const json = body as Record<string, unknown>;
  const ok = (x: unknown) => x as T;

  if (route === "/auth/me" && method === "GET") {
    if (!state.signedIn) throw new ApiError(401, "unauthenticated", "Faça login para continuar.");
    return ok(state.me);
  }
  if (route === "/auth/google" || route === "/auth/demo") return ok(((state.signedIn = true), state.me));
  if (route === "/auth/signout") {
    state.signedIn = false;
    leaveDemo();
    return ok(undefined);
  }
  if (route === "/auth/me" && method === "PATCH") return ok(((state.me.user.locale = json.locale as never), state.me));
  if (route === "/catalog/brief") return ok({ brief, common, presets });
  if (route === "/dashboard") {
    const by_status = { draft: 0, queued: 0, processing: 0, awaiting_approval: 0, completed: 0, failed: 0 };
    const daily: Record<string, { created: number; completed: number; credits: number }> = {};
    for (const v of state.videos) {
      by_status[v.status] += 1;
      const d = (daily[v.created_at.slice(0, 10)] ??= { created: 0, completed: 0, credits: 0 });
      d.created += 1;
      d.completed += Number(v.status === "completed");
      d.credits += v.spent_credits;
    }
    return ok({
      credits: 0,
      credits_enforced: false,
      totals: {
        videos: state.videos.length,
        projects: state.projects.length,
        credits_spent: state.videos.reduce((s, v) => s + v.spent_credits, 0),
      },
      by_status,
      daily: Object.entries(daily).sort().map(([date, v]) => ({ date, ...v })),
      by_project: state.projects.map((p) => ({ project: p.name, videos: state.videos.filter((v) => v.project_id === p.id).length })),
    });
  }
  if (route === "/projects" && method === "GET")
    return ok(state.projects.map((p) => ({ ...p, video_count: state.videos.filter((v) => v.project_id === p.id).length })));
  if (route === "/projects" && method === "POST") {
    const p = { id: uid(), name: String(json.name), created_at: iso(0), updated_at: iso(0), video_count: 0 };
    state.projects.unshift(p);
    return ok(p);
  }
  if (parts[0] === "projects" && parts[1]) {
    const p = state.projects.find((x) => x.id === parts[1]);
    if (!p) throw new ApiError(404, "not_found", "Não encontrado.");
    if (method === "PATCH") return ok(Object.assign(p, { name: json.name }));
    state.projects = state.projects.filter((x) => x !== p);
    state.videos = state.videos.filter((v) => v.project_id !== p.id);
    return ok(undefined);
  }
  if (route === "/videos" && method === "GET") {
    const q = params.get("q")?.toLowerCase();
    const items = state.videos
      .filter((v) => !params.get("project_id") || v.project_id === params.get("project_id"))
      .filter((v) => !params.get("status") || v.status === params.get("status"))
      .filter((v) => !q || v.title.toLowerCase().includes(q))
      .sort((a, b) => b.created_at.localeCompare(a.created_at));
    return ok({ items: items.map(out), total: items.length });
  }
  if (route === "/videos" && method === "POST") {
    const b = json.brief as Brief;
    const v: DemoVideo = sync({
      id: uid(),
      project_id: String(json.project_id),
      title: String(json.title || b.theme),
      status: "draft",
      brief: b,
      pending_approval: null,
      estimate_credits: null,
      estimate_is_approximate: true,
      spent_credits: 0,
      current_step: null,
      error_code: null,
      outputs: {},
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      completed_at: null,
      done: 0,
      approved: [],
    });
    state.videos.unshift(v);
    return ok(detail(v));
  }
  if (parts[0] === "videos" && parts[1]) {
    const v = find(parts[1]);
    if (parts[2] === "generate" || parts[2] === "retry") start(v);
    else if (parts[2] === "approve") {
      v.approved.push(String(json.stage));
      v.pending_approval = null;
      start(v);
    } else if (method === "DELETE") {
      state.videos = state.videos.filter((x) => x !== v);
      return ok(undefined);
    }
    return ok(detail(v));
  }
  if (route === "/notifications" && method === "GET") return ok(state.notifications);
  if (route === "/notifications/read-all") {
    state.notifications.forEach((n) => (n.read_at ??= new Date().toISOString()));
    return ok(undefined);
  }
  if (route === "/billing/packages")
    return ok({ currency: "usd", packages: [5000, 10000, 20000].map((credits) => ({ credits, available: false })) });
  if (route === "/billing/balance") return ok({ credits: 0, credits_enforced: false, transactions: [] });
  if (route === "/billing/checkout") throw new ApiError(503, "payments_unavailable", "Pagamentos indisponíveis no modo demonstração.");
  throw new ApiError(404, "not_found", `Demonstração: rota sem simulação (${method} ${route})`);
}
