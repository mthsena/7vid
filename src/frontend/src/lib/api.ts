/** Cliente do 7Vid Server (/api). Sessão em cookie httpOnly; idioma e dispositivo vão em cabeçalhos. */
import { isDemo } from "./demo-mode";

export type Locale = "pt-BR" | "en-US" | "es-ES";
export type VideoStatus = "draft" | "queued" | "processing" | "awaiting_approval" | "completed" | "failed";
export type ApprovalStage = "script" | "storyboard";
export type Brief = Record<string, unknown> & { theme: string; audience: string; purpose: string };

export interface User {
  id: string;
  email: string;
  name: string;
  avatar_url: string | null;
  locale: Locale;
}
export interface Me {
  user: User;
  credits: number;
  credits_enforced: boolean;
}
export interface Project {
  id: string;
  name: string;
  created_at: string;
  updated_at: string;
  video_count: number;
}
export interface Step {
  name: string;
  paid: boolean;
  gate: ApprovalStage | null;
  status: "pending" | "running" | "done" | "failed";
  cost_credits: number;
}
export interface Video {
  id: string;
  project_id: string;
  title: string;
  status: VideoStatus;
  brief: Brief;
  pending_approval: ApprovalStage | null;
  estimate_credits: number | null;
  estimate_is_approximate: boolean;
  spent_credits: number;
  current_step: string | null;
  error_code: string | null;
  outputs: Record<string, string>;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
}
export interface VideoDetail extends Video {
  effective_brief: Record<string, unknown>;
  steps: Step[];
}
export interface Dashboard {
  credits: number;
  credits_enforced: boolean;
  totals: { videos: number; projects: number; credits_spent: number };
  by_status: Record<VideoStatus, number>;
  daily: { date: string; created: number; completed: number; credits: number }[];
  by_project: { project: string; videos: number }[];
}
export interface Notification {
  id: string;
  kind: "video_completed" | "video_failed" | "approval_needed" | "credits_added";
  video_id: string | null;
  payload: Record<string, unknown>;
  created_at: string;
  read_at: string | null;
}
export interface Preset {
  label: string;
  description: string;
  style: Record<string, unknown>;
}
export interface JsonSchema {
  type?: string | string[];
  enum?: unknown[];
  default?: unknown;
  description?: string;
  properties?: Record<string, JsonSchema>;
  anyOf?: JsonSchema[];
  $ref?: string;
  minimum?: number;
  maxItems?: number;
}
export interface Catalog {
  brief: JsonSchema;
  common: { $defs: Record<string, JsonSchema> };
  presets: { subtitles: Record<string, Preset>; thumbnail: Record<string, Preset> };
}
export interface Balance {
  credits: number;
  credits_enforced: boolean;
  transactions: { id: string; amount: number; kind: string; description: string; created_at: string }[];
}

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

const DEVICE_KEY = "7vid.device";

/** Identificador estável deste navegador, usado pelo servidor no controle de abuso (só o hash é guardado lá). */
export function deviceId(): string {
  let id = localStorage.getItem(DEVICE_KEY);
  if (!id) {
    id = `web-${crypto.randomUUID()}`;
    localStorage.setItem(DEVICE_KEY, id);
  }
  return id;
}

let currentLocale: Locale = "pt-BR";
export function setApiLocale(locale: Locale) {
  currentLocale = locale;
}

export async function api<T>(path: string, init: RequestInit & { json?: unknown } = {}): Promise<T> {
  const { json, headers, ...rest } = init;
  if (isDemo()) {
    const { demoApi } = await import("./demo");
    return demoApi<T>(path, rest.method ?? "GET", json);
  }
  const res = await fetch(`/api${path}`, {
    credentials: "include",
    ...rest,
    headers: {
      Accept: "application/json",
      "Accept-Language": currentLocale,
      "X-Device-Id": deviceId(),
      ...(json !== undefined ? { "Content-Type": "application/json" } : {}),
      ...headers,
    },
    body: json !== undefined ? JSON.stringify(json) : rest.body,
  });
  if (res.status === 204) return undefined as T;
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    const err = body?.error;
    throw new ApiError(res.status, err?.code ?? "network", err?.message ?? res.statusText);
  }
  return body as T;
}
